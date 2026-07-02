from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

from billing_etl.domain.value_objects.money import Money


class BillingInterval(StrEnum):
    MONTHLY = "monthly"
    YEARLY = "yearly"
    WEEKLY = "weekly"


class ProductStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


@dataclass(slots=True)
class Product:
    name: str
    sku: str
    price: Money | Decimal
    billing_interval: BillingInterval
    description: str | None = None
    status: ProductStatus = ProductStatus.ACTIVE
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self) -> None:
        if isinstance(self.price, Decimal):
            object.__setattr__(self, "price", Money(self.price))
        elif not isinstance(self.price, Money):
            raise TypeError("price must be a Money instance or Decimal")

    def update_price(self, new_price: Decimal | Money) -> None:
        new_money = new_price if isinstance(new_price, Money) else Money(new_price)
        object.__setattr__(self, "price", new_money)
        object.__setattr__(self, "updated_at", datetime.utcnow())

    def deactivate(self) -> None:
        object.__setattr__(self, "status", ProductStatus.INACTIVE)
        object.__setattr__(self, "updated_at", datetime.utcnow())

    def archive(self) -> None:
        object.__setattr__(self, "status", ProductStatus.ARCHIVED)
        object.__setattr__(self, "updated_at", datetime.utcnow())
