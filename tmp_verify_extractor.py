from datetime import datetime
from pathlib import Path
from billing_etl.infrastructure.extract.csv_extractor import CSVExtractor

path = Path('tmp_extract_test.csv')
path.write_text('id,name,created_at,updated_at\n1,Alice,2024-01-01T00:00:00,2024-01-02T00:00:00\n2,Bob,2024-01-03T00:00:00,2024-01-04T00:00:00\n', encoding='utf-8')
extractor = CSVExtractor('customers', path)
result = extractor.extract_incremental(since=datetime(2024, 1, 3, 0, 0, 0))
print(result.record_count)
print(result.records[0]['name'])
path.unlink(missing_ok=True)
