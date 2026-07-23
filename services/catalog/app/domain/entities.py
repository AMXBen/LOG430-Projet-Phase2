"""Catalogue de forfaits — domaine (TMF620-inspired)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ProductOffering:
    id: str
    code: str
    name: str
    description: str
    monthly_price: Decimal
    voice_minutes: int
    sms_count: int
    data_mb: int
    plan_type: str  # PREPAID | POSTPAID
    version: str
