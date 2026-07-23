"""Persistance catalogue + seed."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

SEED_PLANS = [
    {
        "code": "ESSENTIEL",
        "name": "Essentiel 5 Go",
        "description": "Forfait postpayé voix/SMS/data — 5 Go national",
        "monthly_price": Decimal("45.00"),
        "voice_minutes": 500,
        "sms_count": 500,
        "data_mb": 5120,
        "plan_type": "POSTPAID",
    },
    {
        "code": "PLUS",
        "name": "Plus 15 Go",
        "description": "Forfait postpayé 15 Go + appels illimités Canada",
        "monthly_price": Decimal("65.00"),
        "voice_minutes": 99999,
        "sms_count": 99999,
        "data_mb": 15360,
        "plan_type": "POSTPAID",
    },
    {
        "code": "PREPAY_10",
        "name": "Prépayé 10$",
        "description": "Crédit prépayé 10$ — recharge manuelle",
        "monthly_price": Decimal("10.00"),
        "voice_minutes": 100,
        "sms_count": 100,
        "data_mb": 1024,
        "plan_type": "PREPAID",
    },
]


class Base(DeclarativeBase):
    pass


class PlanModel(Base):
    __tablename__ = "product_offerings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    monthly_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    voice_minutes: Mapped[int] = mapped_column(nullable=False)
    sms_count: Mapped[int] = mapped_column(nullable=False)
    data_mb: Mapped[int] = mapped_column(nullable=False)
    plan_type: Mapped[str] = mapped_column(String(20), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False, default="1.0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://cantelcox:cantelcox@localhost:5432/catalog_db"
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def init_db_and_seed() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        if session.query(PlanModel).count() == 0:
            for plan in SEED_PLANS:
                session.add(
                    PlanModel(id=str(uuid.uuid4()), version="1.0", **plan)
                )
            session.commit()
