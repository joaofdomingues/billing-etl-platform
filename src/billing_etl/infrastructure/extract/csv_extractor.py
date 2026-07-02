from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any

from loguru import logger

from billing_etl.infrastructure.extract.base import ExtractResult, Extractor


class CSVExtractor(Extractor):
    """Reusable extractor for reading records from CSV files with incremental support."""

    def __init__(self, source_name: str, file_path: str | Path) -> None:
        super().__init__(source_name)
        self._file_path = Path(file_path)

    def extract(self, since: datetime | None = None) -> ExtractResult:
        if not self._file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self._file_path}")

        records: list[dict[str, Any]] = []
        with self._file_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                if since is None:
                    records.append(self._normalize_row(row))
                    continue

                timestamp_value = self._get_timestamp_value(row)
                if timestamp_value is None or timestamp_value >= since:
                    records.append(self._normalize_row(row))

        extracted_at = datetime.utcnow()
        watermark = max((self._get_timestamp_value(record) for record in records if self._get_timestamp_value(record) is not None), default=since or extracted_at)
        logger.info(
            "CSV extraction completed",
            source=self.source_name,
            file=str(self._file_path),
            record_count=len(records),
        )
        return ExtractResult(
            source_name=self.source_name,
            records=records,
            extracted_at=extracted_at,
            watermark=watermark,
            record_count=len(records),
        )

    def _normalize_row(self, row: dict[str, str]) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for key, value in row.items():
            normalized[key] = value.strip() if isinstance(value, str) else value
        return normalized

    def _get_timestamp_value(self, row: dict[str, Any]) -> datetime | None:
        for key in ("updated_at", "created_at", "issued_at", "paid_at", "started_at", "occurred_at"):
            value = row.get(key)
            if not value:
                continue
            try:
                return datetime.fromisoformat(str(value))
            except ValueError:
                continue
        return None
