from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4


class TransactionType(StrEnum):
    CHARGE = "charge"
    REFUND = "refund"
    ADJUSTMENT = "adjustment"
    FEE = "fee"


@dataclass(slots=True)
class Transaction:
    customer_id: UUID
    payment_id: UUID | None
    amount: Decimal
    transaction_type: TransactionType
    description: str
    currency: str = "USD"
    occurred_at: datetime = field(default_factory=datetime.utcnow)
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=datetime.utcnow)
