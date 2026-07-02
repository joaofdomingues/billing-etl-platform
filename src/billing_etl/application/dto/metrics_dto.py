from decimal import Decimal

from pydantic import BaseModel, Field


class MetricsResponseDTO(BaseModel):
    mrr: Decimal
    arr: Decimal
    arpu: Decimal
    churn_rate: Decimal
    clv: Decimal
    active_customers: int
    active_subscriptions: int

    model_config = {"from_attributes": True}
