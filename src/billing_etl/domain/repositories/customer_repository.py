from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from billing_etl.domain.entities.customer import Customer


class CustomerRepository(ABC):
    @abstractmethod
    def add(self, customer: Customer) -> Customer:
        raise NotImplementedError

    @abstractmethod
    def add_many(self, customers: list[Customer]) -> list[Customer]:
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, customer_id: UUID) -> Customer | None:
        raise NotImplementedError

    @abstractmethod
    def list_active(self) -> list[Customer]:
        raise NotImplementedError

    @abstractmethod
    def count_active(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def count_churned_since(self, since: datetime) -> int:
        raise NotImplementedError

    @abstractmethod
    def count_active_at(self, at: datetime) -> int:
        raise NotImplementedError

    @abstractmethod
    def list_updated_since(self, since: datetime) -> list[Customer]:
        raise NotImplementedError
