from datetime import datetime
from decimal import Decimal

from billing_etl.domain.entities.customer import Customer
from billing_etl.domain.entities.invoice import InvoiceStatus
from billing_etl.domain.entities.payment import PaymentStatus
from billing_etl.domain.entities.product import BillingInterval, Product, ProductStatus
from billing_etl.domain.entities.subscription import Subscription, SubscriptionStatus
from billing_etl.domain.services.billing_service import BillingDomainService


def test_product_can_be_deactivated_and_price_updated() -> None:
    product = Product(
        name="Pro",
        sku="pro-monthly",
        description="Professional plan",
        price=Decimal("19.99"),
        billing_interval=BillingInterval.MONTHLY,
    )

    product.deactivate()
    product.update_price(Decimal("24.99"))

    assert product.status == ProductStatus.INACTIVE
    assert product.price.amount == Decimal("24.99")


def test_subscription_lifecycle_transitions() -> None:
    subscription = Subscription(
        customer_id=Customer(email="a@example.com", full_name="Alice").id,
        product_id=Product(name="Starter", sku="starter", price=Decimal("9.99"), billing_interval=BillingInterval.MONTHLY).id,
        plan_name="Starter",
        monthly_amount=Decimal("9.99"),
        status=SubscriptionStatus.ACTIVE,
    )

    subscription.pause()
    subscription.resume()
    subscription.cancel(cancelled_at=datetime.utcnow())

    assert subscription.status == SubscriptionStatus.CANCELLED
    assert subscription.cancelled_at is not None


def test_billing_service_creates_invoice_and_marks_payment_complete() -> None:
    customer = Customer(email="billing@example.com", full_name="Bob")
    product = Product(
        name="Business",
        sku="business-monthly",
        price=Decimal("49.99"),
        billing_interval=BillingInterval.MONTHLY,
    )
    subscription = Subscription(
        customer_id=customer.id,
        product_id=product.id,
        plan_name=product.name,
        monthly_amount=product.price.amount,
        status=SubscriptionStatus.ACTIVE,
    )

    service = BillingDomainService()
    invoice = service.create_invoice(subscription, issued_at=datetime.utcnow(), due_days=15)
    payment = service.record_payment(invoice, invoice.amount, payment_method="card")

    assert invoice.status == InvoiceStatus.PAID
    assert payment.status == PaymentStatus.COMPLETED
    assert payment.amount == invoice.amount
