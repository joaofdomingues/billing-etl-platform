from abc import ABC, abstractmethod
from datetime import datetime

from billing_etl.domain.entities.payment import Payment


class PaymentRepository(ABC):
    @abstractmethod
    def add(self, payment: Payment) -> Payment:
        raise NotImplementedError

    @abstractmethod
    def add_many(self, payments: list[Payment]) -> list[Payment]:
        raise NotImplementedError

    @abstractmethod
    def list_updated_since(self, since: datetime) -> list[Payment]:
        raise NotImplementedError
