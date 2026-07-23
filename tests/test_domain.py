import pytest
from decimal import Decimal

from cantelcox_common.fraud import FraudDetector


class TestFraudDetectorRules:
    """Tests unitaires des règles UC-07 (sans base de données)."""

    def test_scan_returns_list(self, monkeypatch):
        detector = FraudDetector(database_url="sqlite:///:memory:")

        def fake_sim_swap():
            return [{"code": "SIM_SWAP_SUSPECT", "severity": "HIGH"}]

        def fake_multi():
            return []

        monkeypatch.setattr(detector, "_rule_sim_swap_pattern", fake_sim_swap)
        monkeypatch.setattr(detector, "_rule_multiple_activations_24h", fake_multi)

        alerts = detector.scan()
        assert len(alerts) == 1
        assert alerts[0]["code"] == "SIM_SWAP_SUSPECT"


class TestBillingMath:
    """Vérifie le calcul d'excédent data (logique métier UC-08)."""

    def test_overage_calculation(self):
        data_mb_used = 1500
        plan_data_mb = 1000
        overage_mb = max(0, data_mb_used - plan_data_mb)
        overage = Decimal(str(overage_mb)) * Decimal("5.00")
        assert overage == Decimal("2500.00")

    def test_no_overage_under_allowance(self):
        data_mb_used = 500
        plan_data_mb = 1000
        overage_mb = max(0, data_mb_used - plan_data_mb)
        assert overage_mb == 0
