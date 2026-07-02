from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx
from loguru import logger

from billing_etl.infrastructure.extract.base import ExtractResult, Extractor


class RESTAPIExtractor(Extractor):
    """Reusable extractor for REST API sources with incremental filtering."""

    def __init__(self, source_name: str, endpoint: str, *, timeout: float = 10.0) -> None:
        super().__init__(source_name)
        self._endpoint = endpoint
        self._timeout = timeout

    def extract(self, since: datetime | None = None) -> ExtractResult:
        params: dict[str, Any] = {}
        if since is not None:
            params["since"] = since.isoformat()

        with httpx.Client(timeout=self._timeout) as client:
            response = client.get(self._endpoint, params=params)
            response.raise_for_status()
            payload = response.json()

        records = payload if isinstance(payload, list) else payload.get("data", [])
        normalized_records = [self._normalize_record(record) for record in records]
        extracted_at = datetime.utcnow()
        watermark = since or extracted_at
        logger.info(
            "REST API extraction completed",
            source=self.source_name,
            endpoint=self._endpoint,
            record_count=len(normalized_records),
        )
        return ExtractResult(
            source_name=self.source_name,
            records=normalized_records,
            extracted_at=extracted_at,
            watermark=watermark,
            record_count=len(normalized_records),
        )

    def _normalize_record(self, record: dict[str, Any]) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for key, value in record.items():
            normalized[key] = value
        return normalized
