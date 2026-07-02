from datetime import datetime, timedelta

from billing_etl.domain.repositories.customer_repository import CustomerRepository
from billing_etl.domain.repositories.subscription_repository import SubscriptionRepository
from billing_etl.domain.value_objects.metrics import BillingMetrics


class MetricsService:
    """Computes SaaS billing KPIs from repository data."""

    def __init__(
        self,
        customer_repository: CustomerRepository,
        subscription_repository: SubscriptionRepository,
    ) -> None:
        self._customers = customer_repository
        self._subscriptions = subscription_repository

    def calculate(self, period_days: int = 30) -> BillingMetrics:
        period_start = datetime.utcnow() - timedelta(days=period_days)
        active_amounts = self._subscriptions.list_active_amounts()
        active_customers = self._customers.count_active()
        churned = self._customers.count_churned_since(period_start)
        total_at_start = self._customers.count_active_at(period_start)

        return BillingMetrics.calculate(
            active_subscription_amounts=active_amounts,
            active_customers=active_customers,
            churned_customers=churned,
            total_customers_at_period_start=max(total_at_start, 1),
        )
