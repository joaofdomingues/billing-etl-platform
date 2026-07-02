from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from billing_etl.domain.entities.customer import Customer
from billing_etl.domain.repositories.customer_repository import CustomerRepository
from billing_etl.infrastructure.database.models.customer_model import CustomerModel


class SQLAlchemyCustomerRepository(CustomerRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, customer: Customer) -> Customer:
        model = self._to_model(customer)
        self._session.add(model)
        self._session.flush()
        return self._to_entity(model)

    def add_many(self, customers: list[Customer]) -> list[Customer]:
        models = [self._to_model(c) for c in customers]
        self._session.add_all(models)
        self._session.flush()
        return [self._to_entity(m) for m in models]

    def get_by_id(self, customer_id: UUID) -> Customer | None:
        model = self._session.get(CustomerModel, customer_id)
        return self._to_entity(model) if model else None

    def list_active(self) -> list[Customer]:
        stmt = select(CustomerModel).where(CustomerModel.is_active.is_(True))
        return [self._to_entity(m) for m in self._session.scalars(stmt).all()]

    def count_active(self) -> int:
        stmt = select(func.count()).select_from(CustomerModel).where(CustomerModel.is_active.is_(True))
        return int(self._session.scalar(stmt) or 0)

    def count_churned_since(self, since: datetime) -> int:
        stmt = (
            select(func.count())
            .select_from(CustomerModel)
            .where(CustomerModel.is_active.is_(False))
            .where(CustomerModel.deactivated_at >= since)
        )
        return int(self._session.scalar(stmt) or 0)

    def count_active_at(self, at: datetime) -> int:
        stmt = (
            select(func.count())
            .select_from(CustomerModel)
            .where(CustomerModel.created_at <= at)
            .where(
                (CustomerModel.deactivated_at.is_(None)) | (CustomerModel.deactivated_at > at)
            )
        )
        return int(self._session.scalar(stmt) or 0)

    def list_updated_since(self, since: datetime) -> list[Customer]:
        stmt = select(CustomerModel).where(CustomerModel.updated_at >= since)
        return [self._to_entity(m) for m in self._session.scalars(stmt).all()]

    @staticmethod
    def _to_model(customer: Customer) -> CustomerModel:
        return CustomerModel(
            id=customer.id,
            email=customer.email,
            full_name=customer.full_name,
            company=customer.company,
            country=customer.country,
            is_active=customer.is_active,
            deactivated_at=None if customer.is_active else customer.updated_at,
            created_at=customer.created_at,
            updated_at=customer.updated_at,
        )

    @staticmethod
    def _to_entity(model: CustomerModel) -> Customer:
        return Customer(
            id=model.id,
            email=model.email,
            full_name=model.full_name,
            company=model.company,
            country=model.country,
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
