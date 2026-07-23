"""Journal d'audit append-only (ADR-002)."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, String, create_engine, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class AuditBase(DeclarativeBase):
    pass


class AuditEventModel(AuditBase):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(128), nullable=False)
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class AuditLogger:
    """Adapter sortant : INSERT uniquement dans audit_db."""

    def __init__(self, database_url: str | None = None) -> None:
        url = database_url or os.getenv(
            "AUDIT_DATABASE_URL",
            "postgresql://cantelcox:cantelcox@postgres:5432/audit_db",
        )
        self._engine = create_engine(url, pool_pre_ping=True)
        AuditBase.metadata.create_all(self._engine)
        self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)

    def log(
        self,
        event_type: str,
        resource_type: str,
        resource_id: str,
        actor_id: str = "system",
        payload: dict[str, Any] | None = None,
        correlation_id: str | UUID | None = None,
    ) -> None:
        with self._session_factory() as session:
            session.add(
                AuditEventModel(
                    event_type=event_type,
                    actor_id=actor_id,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    payload=payload,
                    correlation_id=str(correlation_id) if correlation_id else None,
                )
            )
            session.commit()

    def health_check(self) -> bool:
        try:
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False
