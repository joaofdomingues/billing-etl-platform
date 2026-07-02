import polars as pl

from billing_etl.infrastructure.validation.data_validator import DataValidator


def test_validator_accepts_valid_customers_frame() -> None:
    frame = pl.DataFrame(
        {
            "id": ["1"],
            "email": ["user@example.com"],
            "full_name": ["Jane Doe"],
            "is_active": [True],
        }
    )
    report = DataValidator().validate_dataframe(frame, "customers")
    assert report.is_valid is True
    assert report.row_count == 1


def test_validator_rejects_missing_columns() -> None:
    frame = pl.DataFrame({"id": ["1"], "email": ["user@example.com"]})
    report = DataValidator().validate_dataframe(frame, "customers")
    assert report.is_valid is False
    assert any("Missing required columns" in error for error in report.errors)


def test_validator_rejects_negative_amounts() -> None:
    frame = pl.DataFrame(
        {
            "id": ["1"],
            "customer_id": ["c1"],
            "subscription_id": ["s1"],
            "amount": [-10.0],
            "status": ["issued"],
        }
    )
    report = DataValidator().validate_dataframe(frame, "invoices")
    assert report.is_valid is False
