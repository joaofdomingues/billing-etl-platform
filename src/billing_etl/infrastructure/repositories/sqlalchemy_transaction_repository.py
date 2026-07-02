from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from billing_etl.domain.entities.transaction import Transaction
from billing_etl.domain.repositories.transaction_repository import TransactionRepository
from billing_etl.infrastructure.database.models.transaction_model import TransactionModel


class SQLAlchemyTransactionRepository(TransactionRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, transaction: Transaction) -> Transaction:
        model = self._to_model(transaction)
        self._session.add(model)
        self._session.flush()
        return self._to_entity(model)

    def add_many(self, transactions: list[Transaction]) -> list[Transaction]:
        models = [self._to_model(t) for t in transactions]
        self._session.add_all(models)
        self._session.flush()
        return [self._to_entity(m) for m in models]

    def list_updated_since(self, since: datetime) -> list[Transaction]:
        stmt = select(TransactionModel).where(TransactionModel.updated_at >= since)
        return [self._to_entity(m) for m in self._session.scalars(stmt).all()]

    @staticmethod
    def _to_model(transaction: Transaction) -> TransactionModel:
        return TransactionModel(
            id=transaction.id,
            customer_id=transaction.customer_id,
            payment_id=transaction.payment_id,
            amount=transaction.amount,
            currency=transaction.currency,
            transaction_type=transaction.transaction_type,
            description=transaction.description,
            occurred_at=transaction.occurred_at,
            created_at=transaction.created_at,
            updated_at=transaction.created_at,
        )

    @staticmethod
    def _to_entity(model: TransactionModel) -> Transaction:
        return Transaction(
            id=model.id,
            customer_id=model.customer_id,
            payment_id=model.payment_id,
            amount=model.amount,
            currency=model.currency,
            transaction_type=model.transaction_type,
            description=model.description,
            occurred_at=model.occurred_at,
            created_at=model.created_at,
        )
