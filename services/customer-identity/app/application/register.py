"""Cas d'utilisation — inscription et vérification KYC (UC-01)."""

from __future__ import annotations

import os

from cantelcox_common.audit import AuditLogger
from cantelcox_common.errors import DomainError

from app.domain.entities import ProfileStatus
from app.domain.ports import CustomerRepository, OtpRepository
from app.infrastructure.repositories import generate_otp, hash_password


class RegisterCustomerUseCase:
    def __init__(
        self,
        customers: CustomerRepository,
        otp_repo: OtpRepository,
        audit: AuditLogger,
    ) -> None:
        self._customers = customers
        self._otp = otp_repo
        self._audit = audit

    def execute(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        address: str,
        id_document_ref: str,
    ) -> tuple[dict, str | None]:
        if len(password) < 8:
            raise DomainError("WEAK_PASSWORD", "Le mot de passe doit contenir au moins 8 caractères", 422)
        if not id_document_ref.strip():
            raise DomainError("INVALID_ID_DOCUMENT", "Référence de pièce d'identité requise", 422)

        profile = self._customers.create(
            email=email,
            password_hash=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            address=address,
            id_document_ref=id_document_ref,
        )
        code = generate_otp()
        self._otp.store("identity_verification", profile.id, code, ttl_seconds=300)
        self._audit.log(
            "CUSTOMER_REGISTERED",
            "customer",
            profile.id,
            actor_id=profile.id,
            payload={"email": profile.email, "status": profile.status.value},
        )
        dev_otp = code if os.getenv("DEV_EXPOSE_OTP", "false").lower() == "true" else None
        return {
            "id": profile.id,
            "email": profile.email,
            "status": profile.status.value,
            "message": "Profil créé. Vérifiez votre identité avec le code OTP.",
        }, dev_otp


class VerifyIdentityUseCase:
    def __init__(
        self,
        customers: CustomerRepository,
        otp_repo: OtpRepository,
        audit: AuditLogger,
    ) -> None:
        self._customers = customers
        self._otp = otp_repo
        self._audit = audit

    def execute(self, customer_id: str, otp_code: str) -> dict:
        profile = self._customers.get_by_id(customer_id)
        if not profile:
            raise DomainError("CUSTOMER_NOT_FOUND", "Client introuvable", 404)
        if profile.status == ProfileStatus.ACTIVE:
            return {"id": profile.id, "status": profile.status.value, "message": "Profil déjà actif"}
        if not self._otp.verify("identity_verification", customer_id, otp_code):
            raise DomainError("INVALID_OTP", "Code OTP invalide ou expiré", 401)
        updated = self._customers.update_status(customer_id, ProfileStatus.ACTIVE)
        self._audit.log(
            "IDENTITY_VERIFIED",
            "customer",
            customer_id,
            actor_id=customer_id,
            payload={"status": updated.status.value},
        )
        return {
            "id": updated.id,
            "status": updated.status.value,
            "message": "Identité vérifiée. Vous pouvez souscrire une ligne mobile.",
        }
