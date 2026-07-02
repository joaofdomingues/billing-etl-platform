import random
from datetime import datetime, timedelta
from decimal import Decimal

from faker import Faker

from billing_etl.domain.entities.customer import Customer
from billing_etl.domain.entities.invoice import Invoice, InvoiceStatus
from billing_etl.domain.entities.payment import Payment, PaymentStatus
from billing_etl.domain.entities.subscription import Subscription, SubscriptionStatus
from billing_etl.domain.entities.transaction import Transaction, TransactionType


class BillingDataGenerator:
    PLANS = [
        ("starter", Decimal("29.00")),
        ("professional", Decimal("79.00")),
        ("business", Decimal("149.00")),
        ("enterprise", Decimal("499.00")),
    ]

    PAYMENT_METHODS = ["card", "bank_transfer", "paypal", "wire"]

    def __init__(self, seed: int = 42) -> None:
        self._faker = Faker()
        Faker.seed(seed)
        random.seed(seed)

    def generate_customers(self, count: int) -> list[Customer]:
        customers: list[Customer] = []
        for _ in range(count):
            customers.append(
                Customer(
                    email=self._faker.unique.company_email(),
                    full_name=self._faker.name(),
                    company=self._faker.company(),
                    country=self._faker.country_code(),
                    is_active=random.random() > 0.08,
                )
            )
        return customers

    def generate_subscriptions(
        self,
        customers: list[Customer],
        count: int,
    ) -> list[Subscription]:
        if not customers or count == 0:
            return []

        subscriptions: list[Subscription] = []
        for _ in range(count):
            customer = random.choice(customers)
            plan_name, amount = random.choice(self.PLANS)
            status = SubscriptionStatus.ACTIVE
            cancelled_at = None
            if random.random() < 0.12:
                status = SubscriptionStatus.CANCELLED
                cancelled_at = datetime.utcnow() - timedelta(days=random.randint(1, 90))

            subscriptions.append(
                Subscription(
                    customer_id=customer.id,
                    plan_name=plan_name,
                    monthly_amount=amount,
                    status=status,
                    started_at=datetime.utcnow() - timedelta(days=random.randint(30, 720)),
                    cancelled_at=cancelled_at,
                )
            )
        return subscriptions

    def generate_invoices(
        self,
        customers: list[Customer],
        subscriptions: list[Subscription],
        count: int,
    ) -> list[Invoice]:
        if not subscriptions or count == 0:
            return []

        customer_map = {c.id: c for c in customers}
        invoices: list[Invoice] = []
        for _ in range(count):
            subscription = random.choice(subscriptions)
            customer = customer_map[subscription.customer_id]
            if not customer:
                continue
            issued_at = datetime.utcnow() - timedelta(days=random.randint(1, 365))
            status = random.choices(
                [InvoiceStatus.PAID, InvoiceStatus.ISSUED, InvoiceStatus.OVERDUE],
                weights=[0.7, 0.2, 0.1],
            )[0]
            invoices.append(
                Invoice(
                    customer_id=customer.id,
                    subscription_id=subscription.id,
                    amount=subscription.monthly_amount,
                    status=status,
                    issued_at=issued_at,
                    due_at=issued_at + timedelta(days=15),
                )
            )
        return invoices

    def generate_payments(
        self,
        customers: list[Customer],
        invoices: list[Invoice],
        count: int,
    ) -> list[Payment]:
        if not invoices or count == 0:
            return []

        customer_map = {c.id: c for c in customers}
        payable = [i for i in invoices if i.status in {InvoiceStatus.PAID, InvoiceStatus.ISSUED}]
        if not payable:
            return []

        payments: list[Payment] = []
        for _ in range(min(count, len(payable))):
            invoice = random.choice(payable)
            customer = customer_map[invoice.customer_id]
            status = PaymentStatus.COMPLETED if invoice.status == InvoiceStatus.PAID else (
                PaymentStatus.PENDING if random.random() > 0.15 else PaymentStatus.FAILED
            )
            payments.append(
                Payment(
                    invoice_id=invoice.id,
                    customer_id=customer.id,
                    amount=invoice.amount,
                    currency=invoice.currency,
                    status=status,
                    paid_at=invoice.issued_at + timedelta(days=random.randint(0, 10)),
                    payment_method=random.choice(self.PAYMENT_METHODS),
                )
            )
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
                        occurred_at=datetime.utcnow() - timedelta(days=random.randint(1, 180)),
                    )
                )
        return transactions[:count]
