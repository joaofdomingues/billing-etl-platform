from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from billing_etl.application.dto.generation_dto import GenerationRequestDTO, GenerationResultDTO
from billing_etl.application.use_cases.generate_data import GenerateBillingDataUseCase
from billing_etl.infrastructure.config.settings import get_settings
from billing_etl.infrastructure.generators.faker_generator import BillingDataGenerator
from billing_etl.infrastructure.repositories.sqlalchemy_customer_repository import (
    SQLAlchemyCustomerRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_invoice_repository import (
    SQLAlchemyInvoiceRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_payment_repository import (
    SQLAlchemyPaymentRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_subscription_repository import (
    SQLAlchemySubscriptionRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_transaction_repository import (
    SQLAlchemyTransactionRepository,
)
from billing_etl.presentation.api.dependencies import get_db

router = APIRouter()


@router.post("/generate", response_model=GenerationResultDTO)
def generate_billing_data(
    payload: GenerationRequestDTO | None = None,
    session: Session = Depends(get_db),
) -> GenerationResultDTO:
    settings = get_settings()
    request = payload or GenerationRequestDTO(
        customers=settings.generation_default_customer_count,
        seed=settings.generation_random_seed,
    )
    generator = BillingDataGenerator(seed=request.seed or settings.generation_random_seed)
    use_case = GenerateBillingDataUseCase(
        customer_repository=SQLAlchemyCustomerRepository(session),
        subscription_repository=SQLAlchemySubscriptionRepository(session),
        invoice_repository=SQLAlchemyInvoiceRepository(session),
        payment_repository=SQLAlchemyPaymentRepository(session),
        transaction_repository=SQLAlchemyTransactionRepository(session),
        generator=generator,
    )
    return use_case.execute(request)
