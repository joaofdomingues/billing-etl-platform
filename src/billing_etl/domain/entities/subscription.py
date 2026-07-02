from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4


class SubscriptionStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


@dataclass(slots=True)
class Subscription:
    customer_id: UUID
    plan_name: str
    monthly_amount: Decimal
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    product_id: UUID | None = None
    started_at: datetime = field(default_factory=datetime.utcnow)
    cancelled_at: datetime | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def is_active(self) -> bool:
        return self.status == SubscriptionStatus.ACTIVE

    def activate(self) -> None:
        self.status = SubscriptionStatus.ACTIVE
        self.updated_at = datetime.utcnow()

    def pause(self) -> None:
        self.status = SubscriptionStatus.PAUSED
        self.updated_at = datetime.utcnow()

    def resume(self) -> None:
        self.status = SubscriptionStatus.ACTIVE
        self.updated_at = datetime.utcnow()

    def cancel(self, cancelled_at: datetime | None = None) -> None:
        self.status = SubscriptionStatus.CANCELLED
        self.cancelled_at = cancelled_at or datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def expire(self) -> None:
        self.status = SubscriptionStatus.EXPIRED
        self.updated_at = datetime.utcnow()
