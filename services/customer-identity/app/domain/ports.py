"""Ports de persistance — interfaces que le domaine attend."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from app.domain.entities import ProfileStatus, SubscriberProfile


class CustomerRepository(ABC):
    @abstractmethod
    def create(
        self,
        email: str,
        password_hash: str,
        first_name: str,
        last_name: str,
        address: str,
        id_document_ref: str,
    ) -> SubscriberProfile:
        ...

    @abstractmethod
    def get_by_id(self, customer_id: str) -> Optional[SubscriberProfile]:
        ...

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[tuple[SubscriberProfile, str]]:
        ...

    @abstractmethod
    def update_status(self, customer_id: str, status: ProfileStatus) -> SubscriberProfile:
        ...


class OtpRepository(ABC):
    @abstractmethod
    def store(self, purpose: str, subject: str, code: str, ttl_seconds: int) -> None:
        ...

    @abstractmethod
    def verify(self, purpose: str, subject: str, code: str) -> bool:
        ...
