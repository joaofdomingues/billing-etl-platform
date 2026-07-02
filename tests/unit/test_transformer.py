import polars as pl

from billing_etl.infrastructure.transform.polars_transformer import BillingPolarsTransformer


def test_monthly_revenue_groups_invoices_by_month() -> None:
    invoices = pl.DataFrame(
        {
            "id": [1, 2],
            "customer_id": [1, 2],
            "subscription_id": [10, 20],
            "amount": [100.0, 50.0],
            "currency": ["USD", "USD"],
            "status": ["paid", "issued"],
            "issued_at": ["2024-01-15T00:00:00", "2024-02-10T00:00:00"],
        }
    )

    transformer = BillingPolarsTransformer()
    result = transformer.calculate_monthly_revenue(invoices)

    assert result.shape[0] == 2
    assert "month" in result.columns
    assert "revenue" in result.columns


def test_billing_summary_metrics_are_calculated() -> None:
    customers = pl.DataFrame(
        {
            "id": [1, 2],
            "country": ["US", "BR"],
            "is_active": [True, True],
        }
    )
    subscriptions = pl.DataFrame(
        {
            "id": [10, 20],
            "customer_id": [1, 2],
            "plan_name": ["starter", "business"],
            "monthly_amount": [20.0, 40.0],
            "status": ["active", "cancelled"],
        }
    )
    invoices = pl.DataFrame(
        {
            "id": [1, 2],
            "customer_id": [1, 2],
            "subscription_id": [10, 20],
            "amount": [100.0, 80.0],
            "currency": ["USD", "USD"],
            "status": ["paid", "overdue"],
            "issued_at": ["2024-01-15T00:00:00", "2024-02-10T00:00:00"],
        }
    )
    payments = pl.DataFrame(
        {
            "id": [1, 2],
            "invoice_id": [1, 2],
            "customer_id": [1, 2],
            "amount": [100.0, 80.0],
            "currency": ["USD", "USD"],
            "status": ["completed", "failed"],
        }
    )

    transformer = BillingPolarsTransformer()
    summary = transformer.transform_billing_metrics(
        customers_df=customers,
        subscriptions_df=subscriptions,
        invoices_df=invoices,
        payments_df=payments,
    )

    assert summary["active_customers"] == 2
    assert summary["failed_payments"] == 1
    assert summary["mrr"] == 20.0
    assert summary["arr"] == 240.0
    assert summary["revenue_per_customer"] == 90.0
