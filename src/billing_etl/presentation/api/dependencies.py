from collections.abc import Generator

from sqlalchemy.orm import Session

from billing_etl.infrastructure.database.session import get_session_factory


def get_db() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


__all__ = ["get_db"]
