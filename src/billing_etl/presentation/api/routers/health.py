from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from billing_etl.infrastructure.config.settings import get_settings
from billing_etl.presentation.api.dependencies import get_db

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    service: str
    database: str


@router.get("/health", response_model=HealthResponse)
def health_check(session: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()
    db_status = "up"
    try:
        session.execute(text("SELECT 1"))
    except Exception:
        db_status = "down"

    overall = "healthy" if db_status == "up" else "degraded"
    return HealthResponse(
        status=overall,
        timestamp=datetime.now(timezone.utc),
        service=settings.app_name,
        database=db_status,
    )
