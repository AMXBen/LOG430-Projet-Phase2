"""UC-07 — conformité et détection de fraude."""

from __future__ import annotations

from cantelcox_common.audit import AuditLogger
from cantelcox_common.fraud import FraudDetector
from fastapi import APIRouter

router = APIRouter()
_detector = FraudDetector()
_audit = AuditLogger()


@router.get("/v1/compliance/fraud-alerts")
def fraud_alerts():
    """Analyse le journal d'audit et retourne les alertes (lecture seule)."""
    alerts = _detector.scan()
    return {"alerts": alerts, "count": len(alerts)}


@router.post("/v1/compliance/fraud-scan")
def fraud_scan():
    """Déclenche un scan et journalise les alertes (UC-07)."""
    alerts = _detector.scan()
    for alert in alerts:
        _audit.log(
            "FRAUD_ALERT",
            "fraud",
            alert.get("line_id") or alert.get("actor_id", "unknown"),
            actor_id="compliance-system",
            payload=alert,
        )
    _audit.log(
        "FRAUD_SCAN_COMPLETED",
        "fraud",
        "scan",
        actor_id="compliance-system",
        payload={"alert_count": len(alerts)},
    )
    return {"alerts": alerts, "count": len(alerts)}
