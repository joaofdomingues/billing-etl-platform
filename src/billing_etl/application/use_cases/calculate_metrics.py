from billing_etl.application.dto.metrics_dto import MetricsResponseDTO
from billing_etl.domain.services.metrics_service import MetricsService
from loguru import logger


class CalculateMetricsUseCase:
    def __init__(self, metrics_service: MetricsService) -> None:
        self._metrics_service = metrics_service

    def execute(self, period_days: int = 30) -> MetricsResponseDTO:
        logger.info("Calculating billing metrics", period_days=period_days)
        metrics = self._metrics_service.calculate(period_days=period_days)
        return MetricsResponseDTO(
            mrr=metrics.mrr,
            arr=metrics.arr,
            arpu=metrics.arpu,
            churn_rate=metrics.churn_rate,
            clv=metrics.clv,
            active_customers=metrics.active_customers,
            active_subscriptions=metrics.active_subscriptions,
        )
