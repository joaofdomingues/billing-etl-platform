from dataclasses import dataclass
from datetime import datetime

from billing_etl.infrastructure.etl.incremental_loader import IncrementalETLLoader
from loguru import logger


@dataclass(frozen=True, slots=True)
class ETLRunResult:
    pipeline_name: str
    records_processed: int
    watermark: datetime


class RunIncrementalETLUseCase:
    def __init__(self, loader: IncrementalETLLoader) -> None:
        self._loader = loader

    def execute(self, pipeline_name: str) -> ETLRunResult:
        logger.info("Running incremental ETL", pipeline=pipeline_name)
        result = self._loader.run(pipeline_name)
        logger.info(
            "Incremental ETL completed",
            pipeline=pipeline_name,
            records=result.records_processed,
            watermark=result.watermark.isoformat(),
        )
        return ETLRunResult(
            pipeline_name=result.pipeline_name,
            records_processed=result.records_processed,
            watermark=result.watermark,
        )
