from __future__ import annotations

from typing import Any

import polars as pl
from loguru import logger


class BillingPolarsTransformer:
    """Reusable Polars transformations for billing analytics and ETL outputs."""

    def transform_billing_metrics(
        self,
        *,
        customers_df: pl.DataFrame,
        subscriptions_df: pl.DataFrame,
        invoices_df: pl.DataFrame,
        payments_df: pl.DataFrame,
    ) -> dict[str, Any]:
        normalized_customers = self._normalize_customers(customers_df)
        normalized_subscriptions = self._normalize_subscriptions(subscriptions_df)
        normalized_invoices = self._normalize_invoices(invoices_df)
        normalized_payments = self._normalize_payments(payments_df)

        active_customers = int(normalized_customers.filter(pl.col("is_active")).height)
        active_subscriptions = normalized_subscriptions.filter(
            pl.col("status") == "active"
        )
        mrr = float(active_subscriptions.select(pl.col("monthly_amount").sum()).item())
        arr = mrr * 12.0
        revenue_by_customer = normalized_invoices.select(pl.col("amount").sum()).item()
        revenue_per_customer = (
            revenue_by_customer / active_customers if active_customers else 0.0
        )

        failed_payments = int(
            normalized_payments.filter(pl.col("status") == "failed").height
        )
        invoice_status = (
            normalized_invoices.group_by("status")
            .agg(pl.col("amount").sum().alias("revenue"), pl.len().alias("count"))
            .sort("status")
        )
        revenue_by_country = (
            normalized_invoices.join(
                normalized_customers.select(["id", "country"]),
                left_on="customer_id",
                right_on="id",
                how="left",
            )
            .group_by("country")
            .agg(pl.col("amount").sum().alias("revenue"))
            .sort("revenue", descending=True)
        )
        revenue_by_product = (
            normalized_invoices.join(
                normalized_subscriptions.select(["id", "plan_name"]),
                left_on="subscription_id",
                right_on="id",
                how="left",
            )
            .group_by("plan_name")
            .agg(pl.col("amount").sum().alias("revenue"))
            .sort("revenue", descending=True)
        )

        churn_rate = self._calculate_churn_rate(normalized_subscriptions)
        clv = revenue_per_customer / churn_rate if churn_rate > 0 else revenue_per_customer

        summary = {
            "monthly_revenue": self.calculate_monthly_revenue(normalized_invoices).to_dicts(),
            "mrr": mrr,
            "arr": arr,
            "churn_rate": churn_rate,
            "revenue_per_customer": revenue_per_customer,
            "revenue_by_country": revenue_by_country.to_dicts(),
            "revenue_by_product": revenue_by_product.to_dicts(),
            "customer_lifetime_value": clv,
            "active_customers": active_customers,
            "failed_payments": failed_payments,
            "invoice_status": invoice_status.to_dicts(),
        }

        logger.info("Billing metrics transformed", summary=summary)
        return summary

    def calculate_monthly_revenue(self, invoices_df: pl.DataFrame) -> pl.DataFrame:
        normalized = self._normalize_invoices(invoices_df)
        if normalized.is_empty():
            return pl.DataFrame({"month": [], "revenue": []})

        monthly = (
            normalized.with_columns(
                pl.col("issued_at").str.strptime(pl.Datetime, strict=False).alias("issued_at_dt")
            )
            .with_columns(
                pl.col("issued_at_dt").dt.strftime("%Y-%m").alias("month")
            )
            .group_by("month")
            .agg(pl.col("amount").sum().alias("revenue"))
            .sort("month")
        )
        return monthly

    def _normalize_customers(self, customers_df: pl.DataFrame) -> pl.DataFrame:
        if customers_df.is_empty():
            return customers_df
        return customers_df.with_columns(
            pl.col("is_active").cast(pl.Boolean).fill_null(False)
        )

    def _normalize_subscriptions(self, subscriptions_df: pl.DataFrame) -> pl.DataFrame:
        if subscriptions_df.is_empty():
            return subscriptions_df
        return subscriptions_df.with_columns(
            pl.col("monthly_amount").cast(pl.Float64).fill_null(0.0),
            pl.col("status").cast(pl.String).fill_null("active"),
        )

    def _normalize_invoices(self, invoices_df: pl.DataFrame) -> pl.DataFrame:
        if invoices_df.is_empty():
            return invoices_df
        return invoices_df.with_columns(
            pl.col("amount").cast(pl.Float64).fill_null(0.0),
            pl.col("currency").cast(pl.String).fill_null("USD"),
            pl.col("status").cast(pl.String).fill_null("issued"),
        )

    def _normalize_payments(self, payments_df: pl.DataFrame) -> pl.DataFrame:
        if payments_df.is_empty():
            return payments_df
        return payments_df.with_columns(
            pl.col("amount").cast(pl.Float64).fill_null(0.0),
            pl.col("currency").cast(pl.String).fill_null("USD"),
            pl.col("status").cast(pl.String).fill_null("pending"),
        )

    def _calculate_churn_rate(self, subscriptions_df: pl.DataFrame) -> float:
        if subscriptions_df.is_empty():
            return 0.0
        cancelled = subscriptions_df.filter(pl.col("status") == "cancelled").height
        total = subscriptions_df.height
        return cancelled / total if total else 0.0
