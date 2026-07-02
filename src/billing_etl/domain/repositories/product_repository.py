from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from billing_etl.domain.entities.product import Product


class ProductRepository(ABC):
    @abstractmethod
    def add(self, product: Product) -> Product:
        raise NotImplementedError

    @abstractmethod
    def add_many(self, products: list[Product]) -> list[Product]:
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, product_id: UUID) -> Product | None:
        raise NotImplementedError

    @abstractmethod
    def list_active(self) -> list[Product]:
        raise NotImplementedError

    @abstractmethod
    def list_updated_since(self, since: datetime) -> list[Product]:
        raise NotImplementedError
