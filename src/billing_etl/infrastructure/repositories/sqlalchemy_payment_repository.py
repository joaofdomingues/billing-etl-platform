from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from billing_etl.domain.entities.payment import Payment
from billing_etl.domain.repositories.payment_repository import PaymentRepository
from billing_etl.infrastructure.database.models.payment_model import PaymentModel


class SQLAlchemyPaymentRepository(PaymentRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, payment: Payment) -> Payment:
        model = self._to_model(payment)
        self._session.add(model)
        self._session.flush()
        return self._to_entity(model)

    def add_many(self, payments: list[Payment]) -> list[Payment]:
        models = [self._to_model(p) for p in payments]
        self._session.add_all(models)
        self._session.flush()
        return [self._to_entity(m) for m in models]

    def list_updated_since(self, since: datetime) -> list[Payment]:
        stmt = select(PaymentModel).where(PaymentModel.updated_at >= since)
        return [self._to_entity(m) for m in self._session.scalars(stmt).all()]

    @staticmethod
    def _to_model(payment: Payment) -> PaymentModel:
        return PaymentModel(
            id=payment.id,
            invoice_id=payment.invoice_id,
            customer_id=payment.customer_id,
            amount=payment.amount,
            currency=payment.currency,
            status=payment.status,
            paid_at=payment.paid_at,
            payment_method=payment.payment_method,
            created_at=payment.created_at,
            updated_at=payment.updated_at,
        )

    @staticmethod
    def _to_entity(model: PaymentModel) -> Payment:
        return Payment(
            id=model.id,
            invoice_id=model.invoice_id,
            customer_id=model.customer_id,
            amount=model.amount,
            currency=model.currency,
            status=model.status,
            paid_at=model.paid_at,
            payment_method=model.payment_method,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
