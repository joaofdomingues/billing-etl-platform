from abc import ABC, abstractmethod
from datetime import datetime

from billing_etl.domain.entities.invoice import Invoice


class InvoiceRepository(ABC):
    @abstractmethod
    def add(self, invoice: Invoice) -> Invoice:
        raise NotImplementedError

    @abstractmethod
    def add_many(self, invoices: list[Invoice]) -> list[Invoice]:
        raise NotImplementedError

    @abstractmethod
    def list_updated_since(self, since: datetime) -> list[Invoice]:
        raise NotImplementedError
