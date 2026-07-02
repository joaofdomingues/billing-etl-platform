from abc import ABC, abstractmethod
from datetime import datetime

from billing_etl.domain.entities.transaction import Transaction


class TransactionRepository(ABC):
    @abstractmethod
    def add(self, transaction: Transaction) -> Transaction:
        raise NotImplementedError

    @abstractmethod
    def add_many(self, transactions: list[Transaction]) -> list[Transaction]:
        raise NotImplementedError

    @abstractmethod
    def list_updated_since(self, since: datetime) -> list[Transaction]:
        raise NotImplementedError
