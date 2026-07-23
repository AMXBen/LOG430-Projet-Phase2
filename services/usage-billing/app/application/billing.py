"""UC-04 consultation usage, UC-08 facturation, UC-06 paiement."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

import httpx
from cantelcox_common.audit import AuditLogger
from cantelcox_common.errors import DomainError
from sqlalchemy.exc import IntegrityError

from app.infrastructure.database import InvoiceModel, SessionLocal, UsageRecordModel
from app.infrastructure.usage_adapter import UsageClient, get_usage_client

LINES_SERVICE_URL = __import__("os").getenv("LINES_SERVICE_URL", "http://lines-orders:8000")
CATALOG_SERVICE_URL = __import__("os").getenv("CATALOG_SERVICE_URL", "http://catalog:8000")
OVERAGE_RATE_PER_MB = Decimal("5.00")
BASE_TAX_RATE = Decimal("0.15")


class BillingService:
    def __init__(self, usage: UsageClient | None = None, audit: AuditLogger | None = None) -> None:
        self._usage = usage or get_usage_client()
        self._audit = audit or AuditLogger()

    def current_usage(self, line_id: str, auth_header: str) -> dict:
        line = self._fetch_line(line_id, auth_header)
        records = self._usage.get_usage(line["msisdn"])
        plan = httpx.get(
            f"{CATALOG_SERVICE_URL}/v1/catalog/plans/{line['plan_id']}", timeout=5.0
        ).json()
        agg = {"VOICE": 0, "SMS": 0, "DATA": 0}
        for r in records:
            t = r.get("type", "DATA")
            agg[t] = agg.get(t, 0) + int(r.get("quantity", 0))
        return {
            "line_id": line_id,
            "msisdn": line["msisdn"],
            "plan": {"code": plan["code"], "name": plan["name"]},
            "consumed": {
                "voice_seconds": agg["VOICE"],
                "sms_count": agg["SMS"],
                "data_bytes": agg["DATA"],
            },
            "allowance": {
                "voice_minutes": plan["voice_minutes"],
                "sms_count": plan["sms_count"],
                "data_mb": plan["data_mb"],
            },
        }

    def compute_invoice(self, line_id: str, customer_id: str, cycle: str, auth_header: str) -> dict:
        line = self._fetch_line(line_id, auth_header)
        usage = self.current_usage(line_id, auth_header)
        plan = httpx.get(
            f"{CATALOG_SERVICE_URL}/v1/catalog/plans/{line['plan_id']}", timeout=5.0
        ).json()
        base = Decimal(str(plan["monthly_price"]))
        data_mb_used = usage["consumed"]["data_bytes"] / (1024 * 1024)
        overage_mb = max(0, data_mb_used - plan["data_mb"])
        overage = Decimal(str(overage_mb)) * OVERAGE_RATE_PER_MB
        subtotal = base + overage
        tax = (subtotal * BASE_TAX_RATE).quantize(Decimal("0.01"))
        total = (subtotal + tax).quantize(Decimal("0.01"))

        invoice_id = str(uuid.uuid4())
        try:
            with SessionLocal() as session:
                session.add(
                    InvoiceModel(
                        id=invoice_id,
                        customer_id=customer_id,
                        line_id=line_id,
                        msisdn=line["msisdn"],
                        billing_cycle_id=cycle,
                        amount=total,
                        status="ISSUED",
                    )
                )
                session.commit()
        except IntegrityError:
            with SessionLocal() as session:
                existing = (
                    session.query(InvoiceModel)
                    .filter_by(billing_cycle_id=cycle, msisdn=line["msisdn"])
                    .first()
                )
                if existing:
                    return self._invoice_dict(existing)
            raise

        self._audit.log(
            "INVOICE_ISSUED",
            "invoice",
            invoice_id,
            actor_id=customer_id,
            payload={"cycle": cycle, "amount": str(total)},
        )
        return {
            "id": invoice_id,
            "line_id": line_id,
            "msisdn": line["msisdn"],
            "billing_cycle_id": cycle,
            "amount": float(total),
            "status": "ISSUED",
        }

    def pay_invoice(self, invoice_id: str, customer_id: str) -> dict:
        with SessionLocal() as session:
            inv = session.get(InvoiceModel, invoice_id)
            if not inv:
                raise DomainError("INVOICE_NOT_FOUND", "Facture introuvable", 404)
            if inv.customer_id != customer_id:
                raise DomainError("FORBIDDEN", "Accès refusé", 403)
            if inv.status == "PAID":
                return self._invoice_dict(inv)
            inv.status = "PAID"
            session.commit()
            session.refresh(inv)
        self._audit.log("INVOICE_PAID", "invoice", invoice_id, actor_id=customer_id)
        return self._invoice_dict(inv)

    def list_invoices(self, customer_id: str) -> list[dict]:
        with SessionLocal() as session:
            rows = session.query(InvoiceModel).filter_by(customer_id=customer_id).all()
            return [self._invoice_dict(r) for r in rows]

    def seed_demo_usage(self, msisdn: str) -> None:
        """Injecte des CDR locaux pour démo sans free5GC."""
        import random
        from datetime import timedelta

        now = datetime.now(timezone.utc)
        with SessionLocal() as session:
            for i in range(5):
                session.add(
                    UsageRecordModel(
                        cdr_id=str(uuid.uuid4()),
                        msisdn=msisdn,
                        usage_type=random.choice(["VOICE", "SMS", "DATA"]),
                        quantity=random.randint(100, 5000000),
                        recorded_at=now - timedelta(days=i),
                    )
                )
            session.commit()

    @staticmethod
    def _invoice_dict(inv: InvoiceModel) -> dict:
        return {
            "id": inv.id,
            "customer_id": inv.customer_id,
            "line_id": inv.line_id,
            "msisdn": inv.msisdn,
            "billing_cycle_id": inv.billing_cycle_id,
            "amount": float(inv.amount),
            "status": inv.status,
        }

    @staticmethod
    def _fetch_line(line_id: str, auth_header: str) -> dict:
        r = httpx.get(
            f"{LINES_SERVICE_URL}/v1/lines/{line_id}",
            headers={"Authorization": auth_header},
            timeout=5.0,
        )
        if r.status_code == 404:
            raise DomainError("LINE_NOT_FOUND", "Ligne introuvable", 404)
        if r.status_code >= 400:
            raise DomainError("LINE_FETCH_FAILED", "Impossible de récupérer la ligne", 502)
        return r.json()
