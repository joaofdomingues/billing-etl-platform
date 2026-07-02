from pydantic import BaseModel, Field


class GenerationRequestDTO(BaseModel):
    customers: int = Field(default=100, ge=1, le=100_000)
    subscriptions: int = Field(default=150, ge=0, le=100_000)
    invoices: int = Field(default=500, ge=0, le=500_000)
    payments: int = Field(default=450, ge=0, le=500_000)
    transactions: int = Field(default=1000, ge=0, le=1_000_000)
    seed: int | None = Field(default=42, ge=0)


class GenerationResultDTO(BaseModel):
    customers_created: int
    subscriptions_created: int
    invoices_created: int
    payments_created: int
    transactions_created: int
