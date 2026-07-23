"""Routes REST — adapters entrants (UC-01, UC-02)."""

from __future__ import annotations

from fastapi import APIRouter, Header, Response

from app.api.schemas import (
    LoginRequest,
    MfaVerifyRequest,
    RegisterRequest,
    VerifyIdentityRequest,
)
from app.application.authenticate import AuthenticateUseCase
from app.application.register import RegisterCustomerUseCase, VerifyIdentityUseCase
from app.infrastructure.repositories import SqlAlchemyCustomerRepository, SqlAlchemyOtpRepository
from cantelcox_common.audit import AuditLogger

router = APIRouter()
_customers = SqlAlchemyCustomerRepository()
_otp = SqlAlchemyOtpRepository()
_audit = AuditLogger()


@router.post("/v1/customers", status_code=201)
def register_customer(body: RegisterRequest, response: Response):
    uc = RegisterCustomerUseCase(_customers, _otp, _audit)
    result, dev_otp = uc.execute(
        email=body.email,
        password=body.password,
        first_name=body.first_name,
        last_name=body.last_name,
        address=body.address,
        id_document_ref=body.id_document_ref,
    )
    if dev_otp:
        response.headers["X-Dev-OTP"] = dev_otp
    return result


@router.post("/v1/customers/{customer_id}/verify-identity")
def verify_identity(customer_id: str, body: VerifyIdentityRequest, response: Response):
    uc = VerifyIdentityUseCase(_customers, _otp, _audit)
    return uc.execute(customer_id, body.otp_code)


@router.get("/v1/customers/{customer_id}")
def get_customer(customer_id: str):
    profile = _customers.get_by_id(customer_id)
    if not profile:
        from cantelcox_common.errors import DomainError
        raise DomainError("CUSTOMER_NOT_FOUND", "Client introuvable", 404)
    return {
        "id": profile.id,
        "email": profile.email,
        "first_name": profile.first_name,
        "last_name": profile.last_name,
        "status": profile.status.value,
    }


@router.post("/v1/auth/login")
def login(body: LoginRequest, response: Response):
    uc = AuthenticateUseCase(_customers, _otp, _audit)
    result, dev_otp = uc.login(body.email, body.password)
    if dev_otp:
        response.headers["X-Dev-OTP"] = dev_otp
    return result


@router.post("/v1/auth/mfa/verify")
def verify_mfa(body: MfaVerifyRequest):
    uc = AuthenticateUseCase(_customers, _otp, _audit)
    return uc.verify_mfa(body.mfa_token, body.otp_code)
