from decimal import Decimal

from billing_etl.domain.entities.customer import Customer
from billing_etl.domain.entities.subscription import Subscription, SubscriptionStatus
from billing_etl.infrastructure.repositories.sqlalchemy_customer_repository import (
    SQLAlchemyCustomerRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_subscription_repository import (
    SQLAlchemySubscriptionRepository,
)


def test_metrics_endpoint_returns_kpis(client, db_session) -> None:
    customer_repo = SQLAlchemyCustomerRepository(db_session)
    subscription_repo = SQLAlchemySubscriptionRepository(db_session)

    customer = customer_repo.add(
        Customer(email="metrics@example.com", full_name="Metrics User", country="US")
    )
    subscription_repo.add(
        Subscription(
            customer_id=customer.id,
            plan_name="professional",
            monthly_amount=Decimal("79.00"),
            status=SubscriptionStatus.ACTIVE,
        )
    )
    db_session.commit()

    response = client.get("/api/v1/metrics?period_days=30")
    assert response.status_code == 200
    payload = response.json()
    assert Decimal(payload["mrr"]) >= Decimal("79.00")
    assert payload["active_customers"] >= 1
    assert payload["active_subscriptions"] >= 1
