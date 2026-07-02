from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable

import polars as pl
from loguru import logger
from sqlalchemy import text
from sqlalchemy.orm import Session

from billing_etl.infrastructure.config.settings import Settings
from billing_etl.infrastructure.database.models.etl_watermark_model import ETLWatermarkModel
from billing_etl.infrastructure.validation.data_validator import DataValidator, ValidationReport


@dataclass(frozen=True, slots=True)
class ETLPipelineResult:
    pipeline_name: str
    records_processed: int
    watermark: datetime
    validation: ValidationReport


class IncrementalETLLoader:
    """Loads incremental changes using watermark-based extraction and Polars transforms."""

    PIPELINES: dict[str, str] = {
        "customers": "customers",
        "subscriptions": "subscriptions",
        "invoices": "invoices",
        "payments": "payments",
        "transactions": "transactions",
    }

    def __init__(
        self,
        session: Session,
        settings: Settings,
        validator: DataValidator | None = None,
    ) -> None:
        self._session = session
        self._settings = settings
        self._validator = validator or DataValidator()

    def run(self, pipeline_name: str) -> ETLPipelineResult:
        """Backwards-compatible single-call pipeline used by existing code."""
        if pipeline_name not in self.PIPELINES:
            raise ValueError(f"Unknown pipeline: {pipeline_name}")

        watermark = self.get_watermark(pipeline_name)
        frame = self.extract_rows(pipeline_name, watermark=watermark)
        validation = self.validate_frame(frame, pipeline_name)
        transformed = self.transform_frame(frame, pipeline_name)

        records = len(transformed)
        new_watermark = datetime.utcnow()
        self.load_watermark(pipeline_name, watermark=new_watermark)

        self._session.commit()

        logger.info(
            "ETL pipeline finished",
            pipeline=pipeline_name,
            records=records,
            valid=validation.is_valid,
            errors=len(validation.errors),
        )
        return ETLPipelineResult(
            pipeline_name=pipeline_name,
            records_processed=records,
            watermark=new_watermark,
            validation=validation,
        )

    # ---- Stage helpers (used by Airflow to split Extract/Validate/Transform/Load) ----

    def get_watermark(self, pipeline_name: str) -> datetime:
        model = self._session.get(ETLWatermarkModel, pipeline_name)
        if model:
            return model.last_processed_at
        lookback = timedelta(days=self._settings.etl_default_lookback_days)
        return datetime.utcnow() - lookback

    def set_watermark(self, pipeline_name: str, watermark: datetime) -> None:
        model = self._session.get(ETLWatermarkModel, pipeline_name)
        if model is None:
            model = ETLWatermarkModel(
                pipeline_name=pipeline_name,
                last_processed_at=watermark,
                updated_at=watermark,
            )
            self._session.add(model)
        else:
            model.last_processed_at = watermark
            model.updated_at = watermark

    def extract_rows(self, pipeline_name: str, *, watermark: datetime) -> pl.DataFrame:
        if pipeline_name not in self.PIPELINES:
            raise ValueError(f"Unknown pipeline: {pipeline_name}")

        table = self.PIPELINES[pipeline_name]
        query = text(
            f"SELECT * FROM {table} WHERE updated_at >= :since OR created_at >= :since"
        )
        result = self._session.connection().execute(query, {"since": watermark})
        columns = result.keys()
        rows = [dict(zip(columns, row, strict=True)) for row in result.fetchall()]
        return pl.DataFrame(rows) if rows else pl.DataFrame()

    def validate_frame(self, frame: pl.DataFrame, pipeline_name: str) -> ValidationReport:
        return self._validator.validate_dataframe(frame, pipeline_name)

    def transform_frame(self, frame: pl.DataFrame, pipeline_name: str) -> pl.DataFrame:
        if frame.is_empty():
            return frame

        transforms: dict[str, Callable[[pl.DataFrame], pl.DataFrame]] = {
            "customers": lambda df: df.with_columns(pl.col("email").str.to_lowercase()),
            "subscriptions": lambda df: df.with_columns(
                pl.col("monthly_amount").cast(pl.Float64)
            ),
            "invoices": lambda df: df.with_columns(pl.col("amount").cast(pl.Float64)),
            "payments": lambda df: df.with_columns(pl.col("amount").cast(pl.Float64)),
            "transactions": lambda df: df.with_columns(pl.col("amount").cast(pl.Float64)),
        }
        return transforms[pipeline_name](frame)

    def load_watermark(self, pipeline_name: str, *, watermark: datetime) -> None:
        """Current project design uses watermark persistence as the 'load' step for incremental extraction."""
        self.set_watermark(pipeline_name, watermark=watermark)

    # ---- Backwards compatible private methods (kept for older callers/tests) ----
    def _get_watermark(self, pipeline_name: str) -> datetime:
        return self.get_watermark(pipeline_name)

    def _set_watermark(self, pipeline_name: str, watermark: datetime) -> None:
        self.set_watermark(pipeline_name, watermark=watermark)
