from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from billing_etl.application.dto.customer_dto import CustomerCreateDTO, CustomerResponseDTO
from billing_etl.domain.entities.customer import Customer
from billing_etl.infrastructure.repositories.sqlalchemy_customer_repository import (
    SQLAlchemyCustomerRepository,
)
from billing_etl.presentation.api.dependencies import get_db

router = APIRouter()


@router.get("/customers", response_model=list[CustomerResponseDTO])
def list_customers(session: Session = Depends(get_db)) -> list[CustomerResponseDTO]:
    repo = SQLAlchemyCustomerRepository(session)
    customers = repo.list_active()
    return [
        CustomerResponseDTO(
            id=c.id,
            email=c.email,
            full_name=c.full_name,
            company=c.company,
            country=c.country,
            is_active=c.is_active,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in customers
    ]


@router.get("/customers/{customer_id}", response_model=CustomerResponseDTO)
def get_customer(customer_id: UUID, session: Session = Depends(get_db)) -> CustomerResponseDTO:
    repo = SQLAlchemyCustomerRepository(session)
    customer = repo.get_by_id(customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return CustomerResponseDTO(
        id=customer.id,
        email=customer.email,
        full_name=customer.full_name,
        company=customer.company,
        country=customer.country,
        is_active=customer.is_active,
        created_at=customer.created_at,
        updated_at=customer.updated_at,
    )


@router.post("/customers", response_model=CustomerResponseDTO, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreateDTO,
    session: Session = Depends(get_db),
) -> CustomerResponseDTO:
    repo = SQLAlchemyCustomerRepository(session)
    customer = Customer(
        email=payload.email,
        full_name=payload.full_name,
        company=payload.company,
        country=payload.country,
    )
    created = repo.add(customer)
    return CustomerResponseDTO(
        id=created.id,
        email=created.email,
        full_name=created.full_name,
        company=created.company,
        country=created.country,
        is_active=created.is_active,
        created_at=created.created_at,
        updated_at=created.updated_at,
    )
