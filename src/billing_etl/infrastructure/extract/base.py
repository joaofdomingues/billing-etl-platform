from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from loguru import logger


@dataclass(frozen=True, slots=True)
class ExtractResult:
    source_name: str
    records: list[dict[str, Any]]
    extracted_at: datetime
    watermark: datetime
    record_count: int


class Extractor(ABC):
    """Base interface for reusable data extractors."""

    def __init__(self, source_name: str) -> None:
        self._source_name = source_name

    @property
    def source_name(self) -> str:
        return self._source_name

    @abstractmethod
    def extract(self, since: datetime | None = None) -> ExtractResult:
        raise NotImplementedError

    def extract_incremental(self, since: datetime | None = None) -> ExtractResult:
        logger.info("Starting incremental extraction", source=self.source_name, since=since)
        result = self.extract(since=since)
        logger.info(
            "Incremental extraction completed",
            source=self.source_name,
            record_count=result.record_count,
            watermark=result.watermark.isoformat(),
        )
        return result
