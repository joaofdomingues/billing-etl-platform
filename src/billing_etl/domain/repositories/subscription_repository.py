from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from billing_etl.domain.entities.subscription import Subscription


class SubscriptionRepository(ABC):
    @abstractmethod
    def add(self, subscription: Subscription) -> Subscription:
        raise NotImplementedError

    @abstractmethod
    def add_many(self, subscriptions: list[Subscription]) -> list[Subscription]:
        raise NotImplementedError

    @abstractmethod
    def list_active_amounts(self) -> list[Decimal]:
        raise NotImplementedError

    @abstractmethod
    def count_active(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def list_updated_since(self, since: datetime) -> list[Subscription]:
        raise NotImplementedError

    @abstractmethod
    def list_by_customer(self, customer_id: UUID) -> list[Subscription]:
        raise NotImplementedError
