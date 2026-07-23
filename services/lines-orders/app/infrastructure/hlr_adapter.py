"""Adapters externes — HLR simulé et free5GC (ports)."""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod

import httpx

logger = logging.getLogger(__name__)


class HlrClient(ABC):
    @abstractmethod
    def provision_subscriber(self, supi: str, msisdn: str, plan_code: str) -> bool:
        ...


class SimulatedHlrAdapter(HlrClient):
    def provision_subscriber(self, supi: str, msisdn: str, plan_code: str) -> bool:
        logger.info("HLR simulé : provision %s / %s plan=%s", supi, msisdn, plan_code)
        return True


class Free5gcHlrAdapter(HlrClient):
    """Anti-corruption layer vers WebConsole free5GC (UC-03)."""

    def __init__(self) -> None:
        self.base_url = os.getenv("FREE5GC_WEBUI_URL", "http://host.docker.internal:5050")
        self.plmn = "20893"
        self._token: str | None = None

    def _login(self, client: httpx.Client) -> str:
        r = client.post(
            f"{self.base_url}/api/login",
            json={"username": "admin", "password": "free5gc"},
        )
        r.raise_for_status()
        return r.json()["token"]

    def provision_subscriber(self, supi: str, msisdn: str, plan_code: str) -> bool:
        with httpx.Client(timeout=15.0) as client:
            token = self._token or self._login(client)
            headers = {"Authorization": f"Bearer {token}"}
            check = client.get(
                f"{self.base_url}/api/subscriber/{supi}/{self.plmn}", headers=headers
            )
            if check.status_code == 200:
                return True
            r = client.post(
                f"{self.base_url}/api/subscriber/{supi}/{self.plmn}",
                headers=headers,
                json={"plmnID": self.plmn, "ueId": supi.replace("imsi-", "")},
            )
            if r.status_code == 401:
                self._token = self._login(client)
                return self.provision_subscriber(supi, msisdn, plan_code)
            r.raise_for_status()
            return True


def get_hlr_client() -> HlrClient:
    if os.getenv("HLR_ENABLED", "false").lower() == "true":
        return Free5gcHlrAdapter()
    return SimulatedHlrAdapter()
