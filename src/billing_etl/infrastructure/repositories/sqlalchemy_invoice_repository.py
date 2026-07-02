from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from billing_etl.domain.entities.invoice import Invoice
from billing_etl.domain.repositories.invoice_repository import InvoiceRepository
from billing_etl.infrastructure.database.models.invoice_model import InvoiceModel


class SQLAlchemyInvoiceRepository(InvoiceRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, invoice: Invoice) -> Invoice:
        model = self._to_model(invoice)
        self._session.add(model)
        self._session.flush()
        return self._to_entity(model)

    def add_many(self, invoices: list[Invoice]) -> list[Invoice]:
        models = [self._to_model(i) for i in invoices]
        self._session.add_all(models)
        self._session.flush()
        return [self._to_entity(m) for m in models]

    def list_updated_since(self, since: datetime) -> list[Invoice]:
        stmt = select(InvoiceModel).where(InvoiceModel.updated_at >= since)
        return [self._to_entity(m) for m in self._session.scalars(stmt).all()]

    @staticmethod
    def _to_model(invoice: Invoice) -> InvoiceModel:
        return InvoiceModel(
            id=invoice.id,
            customer_id=invoice.customer_id,
            subscription_id=invoice.subscription_id,
            amount=invoice.amount,
            currency=invoice.currency,
            status=invoice.status,
            issued_at=invoice.issued_at,
            due_at=invoice.due_at,
            created_at=invoice.created_at,
            updated_at=invoice.updated_at,
        )

    @staticmethod
    def _to_entity(model: InvoiceModel) -> Invoice:
        return Invoice(
            id=model.id,
            customer_id=model.customer_id,
            subscription_id=model.subscription_id,
            amount=model.amount,
            currency=model.currency,
            status=model.status,
            issued_at=model.issued_at,
            due_at=model.due_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
