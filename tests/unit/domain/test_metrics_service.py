from decimal import Decimal

from billing_etl.domain.value_objects.metrics import BillingMetrics
from billing_etl.domain.value_objects.money import Money


def test_money_addition() -> None:
    total = Money(Decimal("10.00")) + Money(Decimal("5.50"))
    assert total.amount == Decimal("10.50")


def test_money_rejects_negative() -> None:
    try:
        Money(Decimal("-1.00"))
        raise AssertionError("Expected ValueError")
    except ValueError:
        pass


def test_billing_metrics_calculation() -> None:
    metrics = BillingMetrics.calculate(
        active_subscription_amounts=[Decimal("100.00"), Decimal("50.00")],
        active_customers=10,
        churned_customers=2,
        total_customers_at_period_start=20,
    )
    assert metrics.mrr == Decimal("150.00")
    assert metrics.arr == Decimal("1800.00")
    assert metrics.arpu == Decimal("15.00")
    assert metrics.active_subscriptions == 2
