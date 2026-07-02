from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from billing_etl.application.dto.metrics_dto import MetricsResponseDTO
from billing_etl.application.use_cases.calculate_metrics import CalculateMetricsUseCase
from billing_etl.domain.services.metrics_service import MetricsService
from billing_etl.infrastructure.repositories.sqlalchemy_customer_repository import (
    SQLAlchemyCustomerRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_subscription_repository import (
    SQLAlchemySubscriptionRepository,
)
from billing_etl.presentation.api.dependencies import get_db

router = APIRouter()


@router.get("/metrics", response_model=MetricsResponseDTO)
def get_metrics(
    period_days: int = Query(default=30, ge=1, le=365),
    session: Session = Depends(get_db),
) -> MetricsResponseDTO:
    customer_repo = SQLAlchemyCustomerRepository(session)
    subscription_repo = SQLAlchemySubscriptionRepository(session)
    metrics_service = MetricsService(customer_repo, subscription_repo)
    use_case = CalculateMetricsUseCase(metrics_service)
    return use_case.execute(period_days=period_days)
