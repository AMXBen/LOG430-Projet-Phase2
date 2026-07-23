"""Adapter usage — local DB ou free5GC usage-api."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

import httpx

from app.infrastructure.database import SessionLocal, UsageRecordModel


class UsageClient(ABC):
    @abstractmethod
    def get_usage(self, msisdn: str, cycle: str | None = None) -> list[dict]:
        ...


class LocalUsageAdapter(UsageClient):
    def get_usage(self, msisdn: str, cycle: str | None = None) -> list[dict]:
        with SessionLocal() as session:
            rows = session.query(UsageRecordModel).filter_by(msisdn=msisdn).all()
            result = []
            for r in rows:
                if cycle and r.recorded_at.strftime("%Y-%m") != cycle:
                    continue
                result.append(
                    {
                        "msisdn": r.msisdn,
                        "type": r.usage_type,
                        "quantity": r.quantity,
                        "recordedAt": r.recorded_at.isoformat(),
                    }
                )
            return result


class Free5gcUsageAdapter(UsageClient):
    def __init__(self) -> None:
        self.base_url = os.getenv("USAGE_API_URL", "http://host.docker.internal:8090")

    def get_usage(self, msisdn: str, cycle: str | None = None) -> list[dict]:
        msisdn_digits = msisdn.lstrip("+")
        url = f"{self.base_url}/usage/{msisdn_digits}"
        if cycle:
            url = f"{self.base_url}/usage/{msisdn_digits}/summary?cycle={cycle}"
            r = httpx.get(url, timeout=10.0)
            r.raise_for_status()
            s = r.json()
            return [
                {"msisdn": msisdn, "type": "VOICE", "quantity": s.get("voiceSeconds", 0), "recordedAt": cycle},
                {"msisdn": msisdn, "type": "SMS", "quantity": s.get("smsCount", 0), "recordedAt": cycle},
                {"msisdn": msisdn, "type": "DATA", "quantity": s.get("dataBytes", 0), "recordedAt": cycle},
            ]
        r = httpx.get(url, timeout=10.0)
        r.raise_for_status()
        return r.json()


def get_usage_client() -> UsageClient:
    if os.getenv("USAGE_SOURCE", "local").lower() == "free5gc":
        return Free5gcUsageAdapter()
    return LocalUsageAdapter()
