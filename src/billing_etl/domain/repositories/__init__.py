"""Repository interfaces (ports)."""

from billing_etl.domain.repositories.customer_repository import CustomerRepository
from billing_etl.domain.repositories.invoice_repository import InvoiceRepository
from billing_etl.domain.repositories.payment_repository import PaymentRepository
from billing_etl.domain.repositories.product_repository import ProductRepository
from billing_etl.domain.repositories.subscription_repository import SubscriptionRepository
from billing_etl.domain.repositories.transaction_repository import TransactionRepository

__all__ = [
    "CustomerRepository",
    "InvoiceRepository",
    "PaymentRepository",
    "ProductRepository",
    "SubscriptionRepository",
    "TransactionRepository",
]
