"""Persistance facturation — exactly-once via UNIQUE(cycle_id, msisdn)."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class UsageRecordModel(Base):
    __tablename__ = "usage_records"
    __table_args__ = (UniqueConstraint("cdr_id", name="uq_cdr_id"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    cdr_id: Mapped[str] = mapped_column(String(64), nullable=False)
    msisdn: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    usage_type: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[int] = mapped_column(nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class InvoiceModel(Base):
    __tablename__ = "invoices"
    __table_args__ = (UniqueConstraint("billing_cycle_id", "msisdn", name="uq_invoice_cycle_msisdn"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    customer_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    line_id: Mapped[str] = mapped_column(String(36), nullable=False)
    msisdn: Mapped[str] = mapped_column(String(20), nullable=False)
    billing_cycle_id: Mapped[str] = mapped_column(String(7), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ISSUED")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://cantelcox:cantelcox@localhost:5432/billing_db"
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def init_db() -> None:
    Base.metadata.create_all(engine)
