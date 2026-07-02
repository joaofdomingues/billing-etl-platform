from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class BillingMetrics:
    """SaaS billing KPIs computed from subscription and customer data."""

    mrr: Decimal
    arr: Decimal
    arpu: Decimal
    churn_rate: Decimal
    clv: Decimal
    active_customers: int
    active_subscriptions: int

    @classmethod
    def calculate(
        cls,
        *,
        active_subscription_amounts: list[Decimal],
        active_customers: int,
        churned_customers: int,
        total_customers_at_period_start: int,
    ) -> "BillingMetrics":
        mrr = sum(active_subscription_amounts, Decimal("0"))
        arr = mrr * Decimal("12")
        arpu = mrr / Decimal(active_customers) if active_customers > 0 else Decimal("0")
        churn_rate = (
            Decimal(churned_customers) / Decimal(total_customers_at_period_start)
            if total_customers_at_period_start > 0
            else Decimal("0")
        )
        clv = arpu / churn_rate if churn_rate > Decimal("0") else arpu * Decimal("24")

        return cls(
            mrr=mrr.quantize(Decimal("0.01")),
            arr=arr.quantize(Decimal("0.01")),
            arpu=arpu.quantize(Decimal("0.01")),
            churn_rate=churn_rate.quantize(Decimal("0.0001")),
            clv=clv.quantize(Decimal("0.01")),
            active_customers=active_customers,
            active_subscriptions=len(active_subscription_amounts),
        )
