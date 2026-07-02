from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from billing_etl.domain.entities.invoice import Invoice, InvoiceStatus
from billing_etl.domain.entities.payment import Payment, PaymentStatus
from billing_etl.domain.entities.subscription import Subscription
from billing_etl.domain.value_objects.money import Money


class InvoiceFactory(Protocol):
    def create_invoice(
        self,
        subscription: Subscription,
        *,
        issued_at: datetime | None = None,
        due_days: int = 15,
    ) -> Invoice:
        ...


@dataclass(slots=True)
class BillingDomainService:
    """Domain service for creating invoices and recording payments."""

    def create_invoice(
        self,
        subscription: Subscription,
        *,
        issued_at: datetime | None = None,
        due_days: int = 15,
    ) -> Invoice:
        if not subscription.is_active:
            raise ValueError("Cannot invoice an inactive subscription")

        invoice_date = issued_at or datetime.utcnow()
        due_date = invoice_date + timedelta(days=due_days)
        amount = Money(subscription.monthly_amount, "USD")
        return Invoice(
            customer_id=subscription.customer_id,
            subscription_id=subscription.id,
            amount=amount.amount,
            currency=amount.currency,
            status=InvoiceStatus.ISSUED,
            issued_at=invoice_date,
            due_at=due_date,
        )

    def record_payment(
        self,
        invoice: Invoice,
        amount: Decimal | Money,
        *,
        payment_method: str = "card",
        paid_at: datetime | None = None,
    ) -> Payment:
        payment_amount = amount if isinstance(amount, Money) else Money(amount, invoice.currency)
        if payment_amount.amount != invoice.amount:
            raise ValueError("Payment amount must match invoice amount")

        invoice.mark_paid()
        return Payment(
            invoice_id=invoice.id,
            customer_id=invoice.customer_id,
            amount=payment_amount.amount,
            currency=payment_amount.currency,
            status=PaymentStatus.COMPLETED,
            paid_at=paid_at or datetime.utcnow(),
            payment_method=payment_method,
        )

    def calculate_prorated_amount(self, subscription: Subscription, days_used: int) -> Money:
        if days_used <= 0:
            raise ValueError("days_used must be positive")

        daily_rate = subscription.monthly_amount / Decimal(30)
        return Money(daily_rate * Decimal(days_used), "USD")

    def get_invoice_reference(self, invoice: Invoice) -> str:
        return f"INV-{invoice.id.hex[:8].upper()}"

    def get_payment_reference(self, payment: Payment) -> str:
        return f"PAY-{payment.id.hex[:8].upper()}"
