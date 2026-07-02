from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from billing_etl.application.use_cases.run_etl import RunIncrementalETLUseCase
from billing_etl.infrastructure.config.settings import get_settings
from billing_etl.infrastructure.etl.incremental_loader import IncrementalETLLoader
from billing_etl.presentation.api.dependencies import get_db

router = APIRouter()


class ETLRunRequest(BaseModel):
    pipeline: str = Field(description="Pipeline name", examples=["customers"])


class ETLRunResponse(BaseModel):
    pipeline_name: str
    records_processed: int
    watermark: datetime


@router.post("/etl/run", response_model=ETLRunResponse)
def run_etl(
    payload: ETLRunRequest,
    session: Session = Depends(get_db),
) -> ETLRunResponse:
    settings = get_settings()
    loader = IncrementalETLLoader(session=session, settings=settings)
    use_case = RunIncrementalETLUseCase(loader)

    try:
        result = use_case.execute(payload.pipeline)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return ETLRunResponse(
        pipeline_name=result.pipeline_name,
        records_processed=result.records_processed,
        watermark=result.watermark,
    )


@router.get("/etl/pipelines")
def list_pipelines() -> dict[str, list[str]]:
    return {"pipelines": list(IncrementalETLLoader.PIPELINES.keys())}
