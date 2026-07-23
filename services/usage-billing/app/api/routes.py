from __future__ import annotations

import os

from cantelcox_common.errors import DomainError
from fastapi import APIRouter, Depends, Header
from jose import jwt
from pydantic import BaseModel

from app.application.billing import BillingService

router = APIRouter()
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret")


def get_auth(authorization: str = Header(...)) -> tuple[str, str]:
    if not authorization.startswith("Bearer "):
        raise DomainError("INVALID_TOKEN", "Jeton Bearer requis", 401)
    token = authorization[7:]
    try:
        customer_id = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])["sub"]
    except Exception:
        raise DomainError("INVALID_TOKEN", "Jeton invalide", 401)
    return customer_id, authorization


class ComputeInvoiceRequest(BaseModel):
    line_id: str
    billing_cycle_id: str  # YYYY-MM


@router.get("/v1/usage/{line_id}")
def get_usage(line_id: str, auth: tuple[str, str] = Depends(get_auth)):
    customer_id, header = auth
    return BillingService().current_usage(line_id, header)


@router.get("/v1/invoices")
def list_invoices(auth: tuple[str, str] = Depends(get_auth)):
    customer_id, _ = auth
    return {"invoices": BillingService().list_invoices(customer_id)}


@router.post("/v1/billing/compute", status_code=201)
def compute_invoice(body: ComputeInvoiceRequest, auth: tuple[str, str] = Depends(get_auth)):
    customer_id, header = auth
    return BillingService().compute_invoice(
        body.line_id, customer_id, body.billing_cycle_id, header
    )


@router.post("/v1/invoices/{invoice_id}/pay")
def pay_invoice(invoice_id: str, auth: tuple[str, str] = Depends(get_auth)):
    customer_id, _ = auth
    return BillingService().pay_invoice(invoice_id, customer_id)


@router.post("/v1/usage/{line_id}/seed-demo", status_code=201)
def seed_demo_usage(line_id: str, auth: tuple[str, str] = Depends(get_auth)):
    """Injecte des CDR de démo pour UC-04/UC-08 (mode local)."""
    _, header = auth
    svc = BillingService()
    line = svc._fetch_line(line_id, header)
    svc.seed_demo_usage(line["msisdn"])
    return {"line_id": line_id, "msisdn": line["msisdn"], "seeded": True}
