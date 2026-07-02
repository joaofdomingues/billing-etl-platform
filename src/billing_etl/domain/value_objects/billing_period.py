from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from billing_etl.domain.entities.product import BillingInterval
from billing_etl.domain.value_objects.money import Money


@dataclass(frozen=True, slots=True)
class BillingPeriod:
    starts_at: datetime
    ends_at: datetime
    interval: BillingInterval

    @property
    def duration_days(self) -> int:
        return (self.ends_at - self.starts_at).days

    def calculate_total(self, unit_price: Decimal | Money) -> Money:
        price = unit_price if isinstance(unit_price, Money) else Money(unit_price)
        return Money(price.amount * Decimal(self.duration_days), price.currency)
