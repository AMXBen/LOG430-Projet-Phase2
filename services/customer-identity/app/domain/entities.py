"""Entités et value objects — couche domaine (sans dépendance framework)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ProfileStatus(str, Enum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    REJECTED = "REJECTED"


@dataclass
class SubscriberProfile:
    id: str
    email: str
    first_name: str
    last_name: str
    address: str
    id_document_ref: str
    status: ProfileStatus
    created_at: datetime

    def can_subscribe_line(self) -> bool:
        return self.status == ProfileStatus.ACTIVE
