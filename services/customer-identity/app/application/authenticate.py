"""Cas d'utilisation — authentification et MFA (UC-02)."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from cantelcox_common.audit import AuditLogger
from cantelcox_common.errors import DomainError
from jose import jwt

from app.domain.entities import ProfileStatus
from app.domain.ports import CustomerRepository, OtpRepository
from app.infrastructure.repositories import generate_otp, verify_password

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))


class AuthenticateUseCase:
    def __init__(
        self,
        customers: CustomerRepository,
        otp_repo: OtpRepository,
        audit: AuditLogger,
    ) -> None:
        self._customers = customers
        self._otp = otp_repo
        self._audit = audit

    def login(self, email: str, password: str) -> tuple[dict, str | None]:
        row = self._customers.get_by_email(email)
        if not row:
            raise DomainError("INVALID_CREDENTIALS", "Identifiants invalides", 401)
        profile, password_hash = row
        if not verify_password(password, password_hash):
            raise DomainError("INVALID_CREDENTIALS", "Identifiants invalides", 401)
        if profile.status != ProfileStatus.ACTIVE:
            raise DomainError("PROFILE_NOT_ACTIVE", "Profil non activé — complétez la vérification KYC", 403)

        code = generate_otp()
        self._otp.store("mfa_login", profile.id, code, ttl_seconds=300)
        mfa_token = jwt.encode(
            {"sub": profile.id, "purpose": "mfa_login", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
            JWT_SECRET,
            algorithm=JWT_ALGORITHM,
        )
        self._audit.log("LOGIN_ATTEMPT", "customer", profile.id, actor_id=profile.id)
        dev_otp = code if os.getenv("DEV_EXPOSE_OTP", "false").lower() == "true" else None
        return {
            "mfa_required": True,
            "mfa_token": mfa_token,
            "message": "Saisissez le code MFA pour compléter la connexion",
        }, dev_otp

    def verify_mfa(self, mfa_token: str, otp_code: str) -> dict:
        try:
            payload = jwt.decode(mfa_token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except Exception:
            raise DomainError("INVALID_MFA_TOKEN", "Jeton MFA invalide ou expiré", 401)
        if payload.get("purpose") != "mfa_login":
            raise DomainError("INVALID_MFA_TOKEN", "Jeton MFA invalide", 401)
        customer_id = payload["sub"]
        if not self._otp.verify("mfa_login", customer_id, otp_code):
            raise DomainError("INVALID_OTP", "Code MFA invalide ou expiré", 401)

        expires = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
        access_token = jwt.encode(
            {"sub": customer_id, "exp": expires, "type": "access"},
            JWT_SECRET,
            algorithm=JWT_ALGORITHM,
        )
        self._audit.log("LOGIN_SUCCESS", "customer", customer_id, actor_id=customer_id)
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": JWT_EXPIRE_MINUTES * 60,
        }

    @staticmethod
    def decode_token(token: str) -> str:
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            return payload["sub"]
        except Exception:
            raise DomainError("INVALID_TOKEN", "Jeton invalide ou expiré", 401)
