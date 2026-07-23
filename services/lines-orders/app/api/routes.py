"""Auth JWT + routes lines/orders."""

from __future__ import annotations

import os

from cantelcox_common.errors import DomainError
from fastapi import APIRouter, Depends, Header
from jose import jwt
from pydantic import BaseModel, Field

from app.application.line_activation import ActivateLineUseCase, CreateOrderUseCase

router = APIRouter()
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret")
JWT_ALGORITHM = "HS256"


class ActivateLineRequest(BaseModel):
    customer_id: str
    plan_id: str
    port_existing: bool = False
    existing_msisdn: str | None = None


class CreateOrderRequest(BaseModel):
    customer_id: str
    plan_id: str
    line_id: str | None = None
    order_type: str = Field(default="CHANGE_PLAN", pattern="^(NEW_LINE|CHANGE_PLAN|ADD_OPTION)$")


def get_customer_id(authorization: str = Header(...)) -> str:
    if not authorization.startswith("Bearer "):
        raise DomainError("INVALID_TOKEN", "Jeton Bearer requis", 401)
    token = authorization[7:]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload["sub"]
    except Exception:
        raise DomainError("INVALID_TOKEN", "Jeton invalide ou expiré", 401)


def require_idempotency_key(idempotency_key: str = Header(..., alias="Idempotency-Key")) -> str:
    if not idempotency_key or len(idempotency_key) < 8:
        raise DomainError("MISSING_IDEMPOTENCY_KEY", "En-tête Idempotency-Key requis", 400)
    return idempotency_key


@router.post("/v1/lines", status_code=201)
def activate_line(
    body: ActivateLineRequest,
    customer_id: str = Depends(get_customer_id),
    idempotency_key: str = Depends(require_idempotency_key),
):
    if body.customer_id != customer_id:
        raise DomainError("FORBIDDEN", "Vous ne pouvez activer une ligne que pour votre propre compte", 403)
    uc = ActivateLineUseCase()
    return uc.execute(
        customer_id=body.customer_id,
        plan_id=body.plan_id,
        idempotency_key=idempotency_key,
        port_existing=body.port_existing,
        existing_msisdn=body.existing_msisdn,
    )


@router.get("/v1/lines/{line_id}")
def get_line(line_id: str, customer_id: str = Depends(get_customer_id)):
    from app.infrastructure.database import MobileLineModel, SessionLocal

    with SessionLocal() as session:
        line = session.get(MobileLineModel, line_id)
        if not line:
            raise DomainError("LINE_NOT_FOUND", "Ligne introuvable", 404)
        if line.customer_id != customer_id:
            raise DomainError("FORBIDDEN", "Accès refusé", 403)
        return {
            "id": line.id,
            "customer_id": line.customer_id,
            "msisdn": line.msisdn,
            "plan_id": line.plan_id,
            "status": line.status,
        }


@router.post("/v1/orders", status_code=201)
def create_order(
    body: CreateOrderRequest,
    customer_id: str = Depends(get_customer_id),
    idempotency_key: str = Depends(require_idempotency_key),
):
    if body.customer_id != customer_id:
        raise DomainError("FORBIDDEN", "Commande non autorisée", 403)
    uc = CreateOrderUseCase()
    return uc.execute(
        customer_id=body.customer_id,
        plan_id=body.plan_id,
        line_id=body.line_id,
        order_type=body.order_type,
        idempotency_key=idempotency_key,
    )
