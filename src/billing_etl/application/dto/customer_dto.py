from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class CustomerCreateDTO(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=255)
    company: str | None = Field(default=None, max_length=255)
    country: str = Field(default="US", min_length=2, max_length=2)


class CustomerResponseDTO(BaseModel):
    id: UUID
    email: str
    full_name: str
    company: str | None
    country: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
