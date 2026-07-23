"""Détection de fraude UC-07 — analyse du journal d'audit append-only."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine, text


class FraudDetector:
    """Règles déterministes sur audit_events (SIM swap, activations rapides)."""

    def __init__(self, database_url: str | None = None) -> None:
        url = database_url or os.getenv(
            "AUDIT_DATABASE_URL",
            "postgresql://cantelcox:cantelcox@postgres:5432/audit_db",
        )
        self._engine = create_engine(url, pool_pre_ping=True)

    def scan(self) -> list[dict]:
        alerts: list[dict] = []
        alerts.extend(self._rule_sim_swap_pattern())
        alerts.extend(self._rule_multiple_activations_24h())
        return alerts

    def _rule_sim_swap_pattern(self) -> list[dict]:
        """LOGIN_SUCCESS suivi de LINE_ACTIVATED < 1 h — pattern SIM swap simplifié."""
        sql = text(
            """
            SELECT a.actor_id, a.created_at AS login_at, b.created_at AS activate_at,
                   b.resource_id AS line_id
            FROM audit_events a
            JOIN audit_events b ON a.actor_id = b.actor_id
            WHERE a.event_type = 'LOGIN_SUCCESS'
              AND b.event_type = 'LINE_ACTIVATED'
              AND b.created_at > a.created_at
              AND b.created_at < a.created_at + interval '1 hour'
            ORDER BY b.created_at DESC
            LIMIT 50
            """
        )
        alerts = []
        with self._engine.connect() as conn:
            for row in conn.execute(sql).mappings():
                alerts.append(
                    {
                        "code": "SIM_SWAP_SUSPECT",
                        "severity": "HIGH",
                        "message": (
                            f"Activation ligne {row['line_id']} moins de 1 h après connexion "
                            f"(acteur {row['actor_id']})"
                        ),
                        "actor_id": row["actor_id"],
                        "line_id": row["line_id"],
                        "detected_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
        return alerts

    def _rule_multiple_activations_24h(self) -> list[dict]:
        """Plus de 2 activations de ligne pour le même acteur en 24 h."""
        sql = text(
            """
            SELECT actor_id, COUNT(*) AS cnt
            FROM audit_events
            WHERE event_type = 'LINE_ACTIVATED'
              AND created_at > NOW() - interval '24 hours'
            GROUP BY actor_id
            HAVING COUNT(*) > 2
            """
        )
        alerts = []
        with self._engine.connect() as conn:
            for row in conn.execute(sql).mappings():
                alerts.append(
                    {
                        "code": "RAPID_MULTI_ACTIVATION",
                        "severity": "MEDIUM",
                        "message": (
                            f"{row['cnt']} activations en 24 h pour l'acteur {row['actor_id']}"
                        ),
                        "actor_id": row["actor_id"],
                        "detected_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
        return alerts
