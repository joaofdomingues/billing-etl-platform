from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4


class PaymentStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


@dataclass(slots=True)
class Payment:
    invoice_id: UUID
    customer_id: UUID
    amount: Decimal
    currency: str = "USD"
    status: PaymentStatus = PaymentStatus.COMPLETED
    paid_at: datetime = field(default_factory=datetime.utcnow)
    payment_method: str = "card"
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
