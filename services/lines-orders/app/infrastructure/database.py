"""Modèles et session DB — lines-orders."""

from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Text, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class MobileLineModel(Base):
    __tablename__ = "mobile_lines"
    __table_args__ = (UniqueConstraint("msisdn", name="uq_msisdn"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    customer_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    msisdn: Mapped[str] = mapped_column(String(20), nullable=False)
    imsi: Mapped[str] = mapped_column(String(20), nullable=False)
    iccid: Mapped[str] = mapped_column(String(25), nullable=False)
    plan_id: Mapped[str] = mapped_column(String(36), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    supi: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ProductOrderModel(Base):
    __tablename__ = "product_orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    customer_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    line_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    plan_id: Mapped[str] = mapped_column(String(36), nullable=False)
    order_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="COMPLETED")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class IdempotencyModel(Base):
    __tablename__ = "idempotency_keys"
    __table_args__ = (UniqueConstraint("idempotency_key", "scope", name="uq_idem"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False)
    scope: Mapped[str] = mapped_column(String(64), nullable=False)
    response_body: Mapped[str] = mapped_column(Text, nullable=False)
    status_code: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://cantelcox:cantelcox@localhost:5432/lines_db"
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def init_db() -> None:
    Base.metadata.create_all(engine)
