from datetime import datetime
from pathlib import Path

from billing_etl.infrastructure.extract.csv_extractor import CSVExtractor


def test_csv_extractor_reads_records_and_uses_incremental_watermark(tmp_path: Path) -> None:
    csv_path = tmp_path / "customers.csv"
    csv_path.write_text(
        "id,name,created_at,updated_at\n"
        "1,Alice,2024-01-01T00:00:00,2024-01-02T00:00:00\n"
        "2,Bob,2024-01-03T00:00:00,2024-01-04T00:00:00\n",
        encoding="utf-8",
    )

    extractor = CSVExtractor("customers", csv_path)
    result = extractor.extract_incremental(since=datetime(2024, 1, 3, 0, 0, 0))

    assert result.record_count == 1
    assert result.records[0]["name"] == "Bob"
