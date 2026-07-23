"""Cas d'utilisation — activation ligne (UC-03) et commandes (UC-05)."""

from __future__ import annotations

import json
import random
import uuid

import httpx
from cantelcox_common.audit import AuditLogger
from cantelcox_common.errors import DomainError

from app.infrastructure.database import (
    IdempotencyModel,
    MobileLineModel,
    ProductOrderModel,
    SessionLocal,
)
from app.infrastructure.hlr_adapter import HlrClient, get_hlr_client

CUSTOMER_SERVICE_URL = __import__("os").getenv(
    "CUSTOMER_SERVICE_URL", "http://customer-identity:8000"
)
CATALOG_SERVICE_URL = __import__("os").getenv("CATALOG_SERVICE_URL", "http://catalog:8000")


def _generate_msisdn() -> str:
    return f"+1438{random.randint(1000000, 9999999)}"


def _generate_imsi() -> str:
    return f"20893{random.randint(1000000000, 9999999999)}"[:15]


class IdempotencyStore:
    @staticmethod
    def get(scope: str, key: str) -> tuple[int, dict] | None:
        with SessionLocal() as session:
            row = (
                session.query(IdempotencyModel)
                .filter_by(idempotency_key=key, scope=scope)
                .first()
            )
            if row:
                return row.status_code, json.loads(row.response_body)
        return None

    @staticmethod
    def save(scope: str, key: str, status_code: int, body: dict) -> None:
        with SessionLocal() as session:
            session.add(
                IdempotencyModel(
                    idempotency_key=key,
                    scope=scope,
                    response_body=json.dumps(body),
                    status_code=status_code,
                )
            )
            session.commit()


class ActivateLineUseCase:
    def __init__(self, hlr: HlrClient | None = None, audit: AuditLogger | None = None) -> None:
        self._hlr = hlr or get_hlr_client()
        self._audit = audit or AuditLogger()

    def _verify_customer(self, customer_id: str) -> None:
        r = httpx.get(f"{CUSTOMER_SERVICE_URL}/v1/customers/{customer_id}", timeout=5.0)
        if r.status_code == 404:
            raise DomainError("CUSTOMER_NOT_FOUND", "Client introuvable", 404)
        if r.json().get("status") != "ACTIVE":
            raise DomainError("CUSTOMER_NOT_VERIFIED", "Le client doit compléter la vérification KYC", 403)

    def _verify_plan(self, plan_id: str) -> dict:
        r = httpx.get(f"{CATALOG_SERVICE_URL}/v1/catalog/plans/{plan_id}", timeout=5.0)
        if r.status_code == 404:
            raise DomainError("PLAN_NOT_FOUND", "Forfait introuvable", 404)
        return r.json()

    def execute(
        self,
        customer_id: str,
        plan_id: str,
        idempotency_key: str,
        port_existing: bool = False,
        existing_msisdn: str | None = None,
    ) -> dict:
        cached = IdempotencyStore.get("activate_line", idempotency_key)
        if cached:
            return cached[1]

        self._verify_customer(customer_id)
        plan = self._verify_plan(plan_id)

        msisdn = existing_msisdn if port_existing and existing_msisdn else _generate_msisdn()
        imsi = _generate_imsi()
        supi = f"imsi-{imsi}"
        iccid = f"8901410{random.randint(10**10, 10**11 - 1)}"

        if not self._hlr.provision_subscriber(supi, msisdn, plan["code"]):
            raise DomainError("HLR_PROVISION_FAILED", "Échec du provisioning réseau", 502)

        line_id = str(uuid.uuid4())
        with SessionLocal() as session:
            existing = session.query(MobileLineModel).filter_by(msisdn=msisdn).first()
            if existing:
                raise DomainError("MSISDN_ALREADY_EXISTS", "MSISDN déjà attribué", 409)
            session.add(
                MobileLineModel(
                    id=line_id,
                    customer_id=customer_id,
                    msisdn=msisdn,
                    imsi=imsi,
                    iccid=iccid,
                    plan_id=plan_id,
                    status="ACTIVE",
                    supi=supi,
                )
            )
            session.commit()

        result = {
            "id": line_id,
            "customer_id": customer_id,
            "msisdn": msisdn,
            "imsi": imsi,
            "supi": supi,
            "plan_id": plan_id,
            "status": "ACTIVE",
        }
        self._audit.log(
            "LINE_ACTIVATED",
            "line",
            line_id,
            actor_id=customer_id,
            payload={"msisdn": msisdn, "plan_code": plan["code"]},
        )
        IdempotencyStore.save("activate_line", idempotency_key, 201, result)
        return result


class CreateOrderUseCase:
    def __init__(self, audit: AuditLogger | None = None) -> None:
        self._audit = audit or AuditLogger()

    def execute(
        self,
        customer_id: str,
        plan_id: str,
        line_id: str | None,
        order_type: str,
        idempotency_key: str,
    ) -> dict:
        cached = IdempotencyStore.get("create_order", idempotency_key)
        if cached:
            return cached[1]

        r = httpx.get(f"{CATALOG_SERVICE_URL}/v1/catalog/plans/{plan_id}", timeout=5.0)
        if r.status_code == 404:
            raise DomainError("PLAN_NOT_FOUND", "Forfait introuvable", 404)

        order_id = str(uuid.uuid4())
        with SessionLocal() as session:
            session.add(
                ProductOrderModel(
                    id=order_id,
                    customer_id=customer_id,
                    line_id=line_id,
                    plan_id=plan_id,
                    order_type=order_type,
                    status="COMPLETED",
                )
            )
            if line_id:
                line = session.get(MobileLineModel, line_id)
                if line:
                    line.plan_id = plan_id
            session.commit()

        result = {
            "id": order_id,
            "customer_id": customer_id,
            "line_id": line_id,
            "plan_id": plan_id,
            "order_type": order_type,
            "status": "COMPLETED",
        }
        self._audit.log("ORDER_CREATED", "order", order_id, actor_id=customer_id, payload=result)
        IdempotencyStore.save("create_order", idempotency_key, 201, result)
        return result
