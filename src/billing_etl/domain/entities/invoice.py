from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4


class InvoiceStatus(StrEnum):
    DRAFT = "draft"
    ISSUED = "issued"
    PAID = "paid"
    OVERDUE = "overdue"
    VOID = "void"


@dataclass(slots=True)
class Invoice:
    customer_id: UUID
    subscription_id: UUID
    amount: Decimal
    currency: str = "USD"
    status: InvoiceStatus = InvoiceStatus.ISSUED
    issued_at: datetime = field(default_factory=datetime.utcnow)
    due_at: datetime = field(default_factory=datetime.utcnow)
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def mark_paid(self) -> None:
        self.status = InvoiceStatus.PAID
        self.updated_at = datetime.utcnow()
