import csv
import random
from collections.abc import Iterable
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

from faker import Faker
from loguru import logger

from billing_etl.domain.entities.customer import Customer
from billing_etl.domain.entities.invoice import Invoice, InvoiceStatus
from billing_etl.domain.entities.payment import Payment, PaymentStatus
from billing_etl.domain.entities.subscription import Subscription, SubscriptionStatus
from billing_etl.domain.entities.transaction import Transaction, TransactionType


class BillingDataGenerator:
    PLANS: list[tuple[str, Decimal]] = [
        ("starter", Decimal("29.00")),
        ("professional", Decimal("79.00")),
        ("business", Decimal("149.00")),
        ("enterprise", Decimal("499.00")),
    ]

    PAYMENT_METHODS = ["card", "bank_transfer", "paypal", "wire"]
    COUNTRY_CURRENCIES: list[tuple[str, str]] = [
        ("US", "USD"),
        ("GB", "GBP"),
        ("DE", "EUR"),
        ("FR", "EUR"),
        ("BR", "BRL"),
        ("CA", "CAD"),
        ("AU", "AUD"),
        ("JP", "JPY"),
        ("IN", "INR"),
        ("MX", "MXN"),
    ]

    def __init__(self, seed: int = 42) -> None:
        self._faker = Faker()
        self._faker.seed_instance(seed)
        random.seed(seed)

    def generate_customers(self, count: int, output_dir: str | None = None) -> list[Customer]:
        customers: list[Customer] = []
        for _ in range(count):
            country, currency = random.choice(self.COUNTRY_CURRENCIES)
            customers.append(
                Customer(
                    email=self._faker.unique.company_email(),
                    full_name=self._faker.name(),
                    company=self._faker.company(),
                    country=country,
                    is_active=random.random() > 0.08,
                )
            )
        if output_dir is not None:
            self._export_entities_to_csv(customers, output_dir, "customers")
        return customers

    def generate_subscriptions(
        self,
        customers: list[Customer],
        count: int,
        output_dir: str | None = None,
    ) -> list[Subscription]:
        if not customers or count == 0:
            return []

        subscriptions: list[Subscription] = []
        for _ in range(count):
            customer = random.choice(customers)
            plan_name, amount = random.choice(self.PLANS)
            status = SubscriptionStatus.ACTIVE
            cancelled_at: datetime | None = None
            started_at = self._random_datetime(days_back=730, minimum_days=30)

            if random.random() < 0.12:
                status = SubscriptionStatus.CANCELLED
                cancelled_at = self._random_datetime(days_back=90, minimum_days=1, anchor=started_at)

            subscriptions.append(
                Subscription(
                    customer_id=customer.id,
                    plan_name=plan_name,
                    monthly_amount=amount,
                    status=status,
                    started_at=started_at,
                    cancelled_at=cancelled_at,
                )
            )
        if output_dir is not None:
            self._export_entities_to_csv(subscriptions, output_dir, "subscriptions")
        return subscriptions

    def generate_invoices(
        self,
        customers: list[Customer],
        subscriptions: list[Subscription],
        count: int,
        output_dir: str | None = None,
    ) -> list[Invoice]:
        if not subscriptions or count == 0:
            return []

        customer_map = {customer.id: customer for customer in customers}
        invoices: list[Invoice] = []
        for _ in range(count):
            subscription = random.choice(subscriptions)
            customer = customer_map.get(subscription.customer_id)
            if customer is None:
                continue

            issued_at = self._random_datetime(days_back=365, minimum_days=1)
            due_at = issued_at + timedelta(days=15)
            status = self._weighted_invoice_status(issued_at)
            currency = self._currency_for_country(customer.country)
            invoices.append(
                Invoice(
                    customer_id=customer.id,
                    subscription_id=subscription.id,
                    amount=subscription.monthly_amount,
                    currency=currency,
                    status=status,
                    issued_at=issued_at,
                    due_at=due_at,
                )
            )
        if output_dir is not None:
            self._export_entities_to_csv(invoices, output_dir, "invoices")
        return invoices

    def generate_payments(
        self,
        customers: list[Customer],
        invoices: list[Invoice],
        count: int,
        output_dir: str | None = None,
    ) -> list[Payment]:
        if not invoices or count == 0:
            return []

        customer_map = {customer.id: customer for customer in customers}
        payable = [invoice for invoice in invoices if invoice.status in {InvoiceStatus.PAID, InvoiceStatus.ISSUED}]
        if not payable:
            return []

        payments: list[Payment] = []
        for _ in range(min(count, len(payable))):
            invoice = random.choice(payable)
            customer = customer_map[invoice.customer_id]
            status = self._weighted_payment_status(invoice)
            paid_at = self._random_datetime(days_back=180, minimum_days=0, anchor=invoice.issued_at)
            payments.append(
                Payment(
                    invoice_id=invoice.id,
                    customer_id=customer.id,
                    amount=invoice.amount,
                    currency=invoice.currency,
                    status=status,
                    paid_at=paid_at,
                    payment_method=random.choice(self.PAYMENT_METHODS),
                )
            )
        if output_dir is not None:
            self._export_entities_to_csv(payments, output_dir, "payments")
        return payments

    def generate_transactions(
        self,
        customers: list[Customer],
        payments: list[Payment],
        count: int,
    ) -> list[Transaction]:
        if not customers or count == 0:
            return []

        transactions: list[Transaction] = []
        for _ in range(count):
            if payments and random.random() < 0.85:
                payment = random.choice(payments)
                transactions.append(
                    Transaction(
                        customer_id=payment.customer_id,
                        payment_id=payment.id,
                        amount=payment.amount,
                        transaction_type=TransactionType.CHARGE,
                        description=f"Payment for invoice via {payment.payment_method}",
                        occurred_at=payment.paid_at,
                    )
                )
            else:
                customer = random.choice(customers)
                tx_type = random.choice(list(TransactionType))
                amount = Decimal(str(round(random.uniform(5, 500), 2)))
                transactions.append(
                    Transaction(
                        customer_id=customer.id,
                        payment_id=None,
                        amount=amount,
                        transaction_type=tx_type,
                        description=self._faker.sentence(nb_words=6),
                        occurred_at=self._random_datetime(days_back=180, minimum_days=1),
                    )
                )
        return transactions[:count]

    def generate_full_billing_dataset(
        self,
        *,
        customers_count: int = 10_000,
        subscriptions_count: int = 25_000,
        invoices_count: int = 50_000,
        payments_count: int = 50_000,
        output_dir: str | None = None,
    ) -> dict[str, int]:
        output_path = Path(output_dir) if output_dir is not None else None
        if output_path is not None:
            output_path.mkdir(parents=True, exist_ok=True)

        logger.info(
            "Generating billing dataset",
            customers=customers_count,
            subscriptions=subscriptions_count,
            invoices=invoices_count,
            payments=payments_count,
            output_dir=str(output_path) if output_path is not None else None,
        )

        customers = self.generate_customers(customers_count, output_dir=str(output_path) if output_path is not None else None)
        subscriptions = self.generate_subscriptions(
            customers,
            subscriptions_count,
            output_dir=str(output_path) if output_path is not None else None,
        )
        invoices = self.generate_invoices(
            customers,
            subscriptions,
            invoices_count,
            output_dir=str(output_path) if output_path is not None else None,
        )
        payments = self.generate_payments(
            customers,
            invoices,
            payments_count,
            output_dir=str(output_path) if output_path is not None else None,
        )

        return {
            "customers": len(customers),
            "subscriptions": len(subscriptions),
            "invoices": len(invoices),
            "payments": len(payments),
        }

    def _weighted_invoice_status(self, issued_at: datetime) -> InvoiceStatus:
        if issued_at < datetime.utcnow() - timedelta(days=45):
            return random.choices(
                [InvoiceStatus.PAID, InvoiceStatus.ISSUED, InvoiceStatus.OVERDUE],
                weights=[0.55, 0.25, 0.20],
            )[0]
        return random.choices(
            [InvoiceStatus.PAID, InvoiceStatus.ISSUED, InvoiceStatus.OVERDUE],
            weights=[0.65, 0.25, 0.10],
        )[0]

    def _weighted_payment_status(self, invoice: Invoice) -> PaymentStatus:
        if invoice.status == InvoiceStatus.OVERDUE:
            return random.choices(
                [PaymentStatus.COMPLETED, PaymentStatus.PENDING, PaymentStatus.FAILED],
                weights=[0.20, 0.50, 0.30],
            )[0]
        return random.choices(
            [PaymentStatus.COMPLETED, PaymentStatus.PENDING, PaymentStatus.FAILED],
            weights=[0.70, 0.20, 0.10],
        )[0]

    def _currency_for_country(self, country_code: str) -> str:
        currency = next((currency for code, currency in self.COUNTRY_CURRENCIES if code == country_code), "USD")
        return currency

    def _random_datetime(
        self,
        *,
        days_back: int,
        minimum_days: int,
        anchor: datetime | None = None,
    ) -> datetime:
        base = anchor or datetime.utcnow()
        delta_days = random.randint(minimum_days, days_back)
        return base - timedelta(days=delta_days)

    def _export_entities_to_csv(
        self,
        entities: Iterable[Any],
        output_dir: str | None,
        filename: str,
    ) -> None:
        if output_dir is None:
            return

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        file_path = output_path / f"{filename}.csv"

        rows = [self._entity_to_row(entity) for entity in entities]
        if not rows:
            return

        with file_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    def _entity_to_row(self, entity: Any) -> dict[str, str]:
        if isinstance(entity, Customer):
            return {
                "id": str(entity.id),
                "email": entity.email,
                "full_name": entity.full_name,
                "company": entity.company or "",
                "country": entity.country,
                "is_active": str(entity.is_active).lower(),
                "created_at": entity.created_at.isoformat(),
                "updated_at": entity.updated_at.isoformat(),
            }

        if isinstance(entity, Subscription):
            return {
                "id": str(entity.id),
                "customer_id": str(entity.customer_id),
                "plan_name": entity.plan_name,
                "monthly_amount": str(entity.monthly_amount),
                "status": entity.status.value,
                "started_at": entity.started_at.isoformat(),
                "cancelled_at": entity.cancelled_at.isoformat() if entity.cancelled_at else "",
                "created_at": entity.created_at.isoformat(),
                "updated_at": entity.updated_at.isoformat(),
            }

        if isinstance(entity, Invoice):
            return {
                "id": str(entity.id),
                "customer_id": str(entity.customer_id),
                "subscription_id": str(entity.subscription_id),
                "amount": str(entity.amount),
                "currency": entity.currency,
                "status": entity.status.value,
                "issued_at": entity.issued_at.isoformat(),
                "due_at": entity.due_at.isoformat(),
                "created_at": entity.created_at.isoformat(),
                "updated_at": entity.updated_at.isoformat(),
            }

        if isinstance(entity, Payment):
            return {
                "id": str(entity.id),
                "invoice_id": str(entity.invoice_id),
                "customer_id": str(entity.customer_id),
                "amount": str(entity.amount),
                "currency": entity.currency,
                "status": entity.status.value,
                "paid_at": entity.paid_at.isoformat(),
                "payment_method": entity.payment_method,
                "created_at": entity.created_at.isoformat(),
                "updated_at": entity.updated_at.isoformat(),
            }

        if isinstance(entity, Transaction):
            return {
                "id": str(entity.id),
                "customer_id": str(entity.customer_id),
                "payment_id": str(entity.payment_id) if entity.payment_id else "",
                "amount": str(entity.amount),
                "transaction_type": entity.transaction_type.value,
                "description": entity.description,
                "occurred_at": entity.occurred_at.isoformat(),
                "created_at": entity.created_at.isoformat(),
            }

        raise TypeError(f"Unsupported entity type: {type(entity)!r}")
