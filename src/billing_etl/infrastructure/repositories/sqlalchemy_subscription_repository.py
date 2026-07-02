from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from billing_etl.domain.entities.subscription import Subscription, SubscriptionStatus
from billing_etl.domain.repositories.subscription_repository import SubscriptionRepository
from billing_etl.infrastructure.database.models.subscription_model import SubscriptionModel


class SQLAlchemySubscriptionRepository(SubscriptionRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, subscription: Subscription) -> Subscription:
        model = self._to_model(subscription)
        self._session.add(model)
        self._session.flush()
        return self._to_entity(model)

    def add_many(self, subscriptions: list[Subscription]) -> list[Subscription]:
        models = [self._to_model(s) for s in subscriptions]
        self._session.add_all(models)
        self._session.flush()
        return [self._to_entity(m) for m in models]

    def list_active_amounts(self) -> list[Decimal]:
        stmt = select(SubscriptionModel.monthly_amount).where(
            SubscriptionModel.status == SubscriptionStatus.ACTIVE
        )
        return list(self._session.scalars(stmt).all())

    def count_active(self) -> int:
        stmt = (
            select(func.count())
            .select_from(SubscriptionModel)
            .where(SubscriptionModel.status == SubscriptionStatus.ACTIVE)
        )
        return int(self._session.scalar(stmt) or 0)

    def list_updated_since(self, since: datetime) -> list[Subscription]:
        stmt = select(SubscriptionModel).where(SubscriptionModel.updated_at >= since)
        return [self._to_entity(m) for m in self._session.scalars(stmt).all()]

    def list_by_customer(self, customer_id: UUID) -> list[Subscription]:
        stmt = select(SubscriptionModel).where(SubscriptionModel.customer_id == customer_id)
        return [self._to_entity(m) for m in self._session.scalars(stmt).all()]

    @staticmethod
    def _to_model(subscription: Subscription) -> SubscriptionModel:
        return SubscriptionModel(
            id=subscription.id,
            customer_id=subscription.customer_id,
            plan_name=subscription.plan_name,
            monthly_amount=subscription.monthly_amount,
            status=subscription.status,
            started_at=subscription.started_at,
            cancelled_at=subscription.cancelled_at,
            created_at=subscription.created_at,
            updated_at=subscription.updated_at,
        )

    @staticmethod
    def _to_entity(model: SubscriptionModel) -> Subscription:
        return Subscription(
            id=model.id,
            customer_id=model.customer_id,
            plan_name=model.plan_name,
            monthly_amount=model.monthly_amount,
            status=model.status,
            started_at=model.started_at,
            cancelled_at=model.cancelled_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
