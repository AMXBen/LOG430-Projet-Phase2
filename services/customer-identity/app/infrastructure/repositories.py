"""Adapters de persistance — implémentent les ports du domaine."""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone

from cantelcox_common.errors import DomainError
from passlib.context import CryptContext
from sqlalchemy import select

from app.domain.entities import ProfileStatus, SubscriberProfile
from app.domain.ports import CustomerRepository, OtpRepository
from app.infrastructure.database import CustomerModel, OtpModel, SessionLocal

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _to_entity(model: CustomerModel) -> SubscriberProfile:
    return SubscriberProfile(
        id=model.id,
        email=model.email,
        first_name=model.first_name,
        last_name=model.last_name,
        address=model.address,
        id_document_ref=model.id_document_ref,
        status=ProfileStatus(model.status),
        created_at=model.created_at,
    )


class SqlAlchemyCustomerRepository(CustomerRepository):
    def create(
        self,
        email: str,
        password_hash: str,
        first_name: str,
        last_name: str,
        address: str,
        id_document_ref: str,
    ) -> SubscriberProfile:
        with SessionLocal() as session:
            existing = session.scalar(select(CustomerModel).where(CustomerModel.email == email))
            if existing:
                raise DomainError("EMAIL_ALREADY_EXISTS", "Cet email est déjà utilisé", 409)
            model = CustomerModel(
                id=str(uuid.uuid4()),
                email=email.lower().strip(),
                password_hash=password_hash,
                first_name=first_name.strip(),
                last_name=last_name.strip(),
                address=address.strip(),
                id_document_ref=id_document_ref.strip(),
                status=ProfileStatus.PENDING.value,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_entity(model)

    def get_by_id(self, customer_id: str) -> SubscriberProfile | None:
        with SessionLocal() as session:
            model = session.get(CustomerModel, customer_id)
            return _to_entity(model) if model else None

    def get_by_email(self, email: str) -> tuple[SubscriberProfile, str] | None:
        with SessionLocal() as session:
            model = session.scalar(
                select(CustomerModel).where(CustomerModel.email == email.lower().strip())
            )
            if not model:
                return None
            return _to_entity(model), model.password_hash

    def update_status(self, customer_id: str, status: ProfileStatus) -> SubscriberProfile:
        with SessionLocal() as session:
            model = session.get(CustomerModel, customer_id)
            if not model:
                raise DomainError("CUSTOMER_NOT_FOUND", "Client introuvable", 404)
            model.status = status.value
            session.commit()
            session.refresh(model)
            return _to_entity(model)


class SqlAlchemyOtpRepository(OtpRepository):
    def store(self, purpose: str, subject: str, code: str, ttl_seconds: int) -> None:
        expires = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
        with SessionLocal() as session:
            session.query(OtpModel).filter(
                OtpModel.purpose == purpose, OtpModel.subject == subject
            ).delete()
            session.add(
                OtpModel(purpose=purpose, subject=subject, code=code, expires_at=expires)
            )
            session.commit()

    def verify(self, purpose: str, subject: str, code: str) -> bool:
        now = datetime.now(timezone.utc)
        with SessionLocal() as session:
            row = session.scalar(
                select(OtpModel).where(
                    OtpModel.purpose == purpose,
                    OtpModel.subject == subject,
                    OtpModel.code == code,
                )
            )
            if not row:
                return False
            if row.expires_at.replace(tzinfo=timezone.utc) < now:
                return False
            session.delete(row)
            session.commit()
            return True


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"
