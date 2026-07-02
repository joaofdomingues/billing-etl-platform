from dataclasses import dataclass, field

import polars as pl


@dataclass(slots=True)
class ValidationReport:
    entity: str
    is_valid: bool
    row_count: int
    errors: list[str] = field(default_factory=list)


class DataValidator:
    """Validates extracted billing data using Polars schema and business rules."""

    REQUIRED_COLUMNS: dict[str, list[str]] = {
        "customers": ["id", "email", "full_name", "is_active"],
        "subscriptions": ["id", "customer_id", "plan_name", "monthly_amount", "status"],
        "invoices": ["id", "customer_id", "subscription_id", "amount", "status"],
        "payments": ["id", "invoice_id", "customer_id", "amount", "status"],
        "transactions": ["id", "customer_id", "amount", "transaction_type"],
    }

    def validate_dataframe(self, frame: pl.DataFrame, entity: str) -> ValidationReport:
        errors: list[str] = []

        if frame.is_empty():
            return ValidationReport(entity=entity, is_valid=True, row_count=0, errors=[])

        required = self.REQUIRED_COLUMNS.get(entity, [])
        missing = [col for col in required if col not in frame.columns]
        if missing:
            errors.append(f"Missing required columns: {', '.join(missing)}")

        if "email" in frame.columns:
            null_emails = frame.filter(pl.col("email").is_null() | (pl.col("email") == "")).height
            if null_emails > 0:
                errors.append(f"Found {null_emails} rows with empty email")

        amount_columns = [c for c in frame.columns if c in {"amount", "monthly_amount"}]
        for column in amount_columns:
            negative = frame.filter(pl.col(column) < 0).height
            if negative > 0:
                errors.append(f"Found {negative} rows with negative {column}")

        return ValidationReport(
            entity=entity,
            is_valid=len(errors) == 0,
            row_count=len(frame),
            errors=errors,
        )
