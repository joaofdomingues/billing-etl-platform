from __future__ import annotations

import pytest
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from billing_etl.infrastructure.load import SQLAlchemyLoadRepository


class Base(DeclarativeBase):
    pass


class AccountModel(Base):
    __tablename__ = "test_accounts"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), nullable=False, unique=True)


@pytest.fixture()
def session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    with session_factory() as db_session:
        yield db_session
    Base.metadata.drop_all(engine)


def test_bulk_insert_persists_rows(session: Session) -> None:
    repo = SQLAlchemyLoadRepository(session)

    inserted = repo.bulk_insert(
        AccountModel,
        [{"id": 1, "email": "alpha@example.com"}, {"id": 2, "email": "beta@example.com"}],
    )

    assert inserted == 2
    assert session.query(AccountModel).count() == 2


def test_bulk_upsert_updates_existing_rows(session: Session) -> None:
    repo = SQLAlchemyLoadRepository(session)
    repo.bulk_insert(AccountModel, [{"id": 1, "email": "alpha@example.com"}])

    updated = repo.bulk_upsert(
        AccountModel,
        [{"id": 1, "email": "alpha.updated@example.com"}],
        unique_key="id",
    )

    assert updated == 1
    account = session.get(AccountModel, 1)
    assert account is not None
    assert account.email == "alpha.updated@example.com"
