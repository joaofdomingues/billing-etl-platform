"""Production-grade billing ETL pipeline DAG."""

from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timedelta
from typing import Any

import polars as pl
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from loguru import logger

from billing_etl.application.dto.generation_dto import GenerationRequestDTO
from billing_etl.application.use_cases.calculate_metrics import CalculateMetricsUseCase
from billing_etl.application.use_cases.generate_data import GenerateBillingDataUseCase
from billing_etl.domain.services.metrics_service import MetricsService
from billing_etl.infrastructure.config.settings import get_settings
from billing_etl.infrastructure.database.models.etl_metric_run_model import ETLMetricRunModel
from billing_etl.infrastructure.database.session import get_session_factory
from billing_etl.infrastructure.etl.incremental_loader import IncrementalETLLoader
from billing_etl.infrastructure.generators.faker_generator import BillingDataGenerator
from billing_etl.infrastructure.logging.setup import bind_context, configure_logging
from billing_etl.infrastructure.repositories.sqlalchemy_customer_repository import (
    SQLAlchemyCustomerRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_invoice_repository import (
    SQLAlchemyInvoiceRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_payment_repository import (
    SQLAlchemyPaymentRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_subscription_repository import (
    SQLAlchemySubscriptionRepository,
)
from billing_etl.infrastructure.repositories.sqlalchemy_transaction_repository import (
    SQLAlchemyTransactionRepository,
)

# Configure loguru once at import time (Airflow imports DAG modules frequently)
try:
    configure_logging(get_settings())
except Exception:
    # Avoid failing DAG parse due to logging misconfiguration
    pass


def _get_session() -> Any:
    settings = get_settings()
    return get_session_factory(settings)()


def _build_generation_use_case(session: Any) -> GenerateBillingDataUseCase:
    customer_repository = SQLAlchemyCustomerRepository(session)
    subscription_repository = SQLAlchemySubscriptionRepository(session)
    invoice_repository = SQLAlchemyInvoiceRepository(session)
    payment_repository = SQLAlchemyPaymentRepository(session)
    transaction_repository = SQLAlchemyTransactionRepository(session)
    generator = BillingDataGenerator(seed=get_settings().generation_random_seed)
    return GenerateBillingDataUseCase(
        customer_repository=customer_repository,
        subscription_repository=subscription_repository,
        invoice_repository=invoice_repository,
        payment_repository=payment_repository,
        transaction_repository=transaction_repository,
        generator=generator,
    )


def _build_metrics_use_case(session: Any) -> CalculateMetricsUseCase:
    customer_repository = SQLAlchemyCustomerRepository(session)
    subscription_repository = SQLAlchemySubscriptionRepository(session)
    metrics_service = MetricsService(
        customer_repository=customer_repository,
        subscription_repository=subscription_repository,
    )
    return CalculateMetricsUseCase(metrics_service=metrics_service)


def notify_failure(context: Any) -> None:
    """
    Production-ish failure notifications:
    - Always logs the full failure context
    - Sends a webhook if FAILURE_WEBHOOK_URL is set
    - Email is handled by Airflow's email_on_failure mechanism (this callback only logs)
    """
    ti = context.get("ti")
    task_id = getattr(ti, "task_id", None) if ti else None
    dag_id = context.get("dag_run") and context["dag_run"].dag_id
    exception = context.get("exception")

    bind_context(
        dag_id=dag_id or context.get("dag").dag_id if context.get("dag") else None,
        task_id=task_id,
        run_id=context.get("run_id"),
    )

    logger.error(
        "Billing ETL pipeline failed",
        dag_id=dag_id,
        task_id=task_id,
        run_id=context.get("run_id"),
        exception=str(exception) if exception else None,
    )

    webhook_url = os.getenv("FAILURE_WEBHOOK_URL")
    if webhook_url:
        payload = {
            "event": "airflow_task_failure",
            "dag_id": dag_id,
            "task_id": task_id,
            "run_id": context.get("run_id"),
            "exception": str(exception) if exception else None,
        }
        try:
            req = urllib.request.Request(
                webhook_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                logger.info("Failure webhook delivered", status_code=resp.status)
        except Exception as e:
            logger.exception("Failure webhook delivery failed", error=str(e))


def generate_fake_data(**context: Any) -> None:
    session = _get_session()
    try:
        bind_context(
            dag_id=context.get("dag").dag_id if context.get("dag") else None,
            task_id=context.get("task_instance").task_id if context.get("task_instance") else None,
            run_id=context.get("run_id"),
        )

        use_case = _build_generation_use_case(session)
        settings = get_settings()
        request = GenerationRequestDTO(
            customers=200,
            subscriptions=250,
            invoices=400,
            payments=350,
            transactions=600,
            seed=settings.generation_random_seed,
        )
        result = use_case.execute(request)
        logger.info("Generated fake billing data", result=result.model_dump())
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def extract(**context: Any) -> dict[str, Any]:
    """
    Extract stage:
    - Reads incremental rows per pipeline entity using current watermark
    - Returns extracted rows per entity via XCom
    """
    session = _get_session()
    try:
        bind_context(
            dag_id=context.get("dag").dag_id if context.get("dag") else None,
            task_id=context.get("task_instance").task_id if context.get("task_instance") else None,
            run_id=context.get("run_id"),
        )

        settings = get_settings()
        loader = IncrementalETLLoader(session=session, settings=settings)
        pipelines = ["customers", "subscriptions", "invoices", "payments", "transactions"]

        extracted: dict[str, dict[str, Any]] = {}
        for pipeline_name in pipelines:
            watermark = loader.get_watermark(pipeline_name)
            frame = loader.extract_rows(pipeline_name, watermark=watermark)
            extracted[pipeline_name] = {
                "watermark": watermark.isoformat(),
                "row_count": frame.height,
                # NOTE: For production, avoid returning full rows via XCom.
                # This project keeps datasets small; if row counts grow, store to staging tables.
                "rows": frame.to_dicts(),
            }
            logger.info("Extracted", pipeline=pipeline_name, row_count=frame.height)

        session.commit()
        return extracted
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def validate(**context: Any) -> dict[str, Any]:
    """
    Validate stage:
    - Re-validates extracted rows using DataValidator
    """
    session = _get_session()
    try:
        bind_context(
            dag_id=context.get("dag").dag_id if context.get("dag") else None,
            task_id=context.get("task_instance").task_id if context.get("task_instance") else None,
            run_id=context.get("run_id"),
        )

        ti = context["ti"]
        extracted = ti.xcom_pull(task_ids="extract") or {}
        settings = get_settings()
        loader = IncrementalETLLoader(session=session, settings=settings)

        results: dict[str, Any] = {}
        for pipeline_name, payload in extracted.items():
            rows = payload.get("rows") or []
            frame = pl.DataFrame(rows) if rows else pl.DataFrame()
            report = loader.validate_frame(frame, pipeline_name)
            results[pipeline_name] = {
                "is_valid": report.is_valid,
                "row_count": report.row_count,
                "errors": report.errors,
            }
            logger.info(
                "Validation result",
                pipeline=pipeline_name,
                is_valid=report.is_valid,
                row_count=report.row_count,
                error_count=len(report.errors),
            )
            if not report.is_valid:
                raise ValueError(f"Validation failed for {pipeline_name}: {report.errors}")

        session.commit()
        return results
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def transform(**context: Any) -> dict[str, Any]:
    """
    Transform stage:
    - Applies Polars transforms per entity
    - Returns transformed row counts (not transformed rows to keep XCom small)
    """
    session = _get_session()
    try:
        bind_context(
            dag_id=context.get("dag").dag_id if context.get("dag") else None,
            task_id=context.get("task_instance").task_id if context.get("task_instance") else None,
            run_id=context.get("run_id"),
        )

        ti = context["ti"]
        extracted = ti.xcom_pull(task_ids="extract") or {}
        settings = get_settings()
        loader = IncrementalETLLoader(session=session, settings=settings)

        transformed_counts: dict[str, int] = {}
        for pipeline_name, payload in extracted.items():
            rows = payload.get("rows") or []
            frame = pl.DataFrame(rows) if rows else pl.DataFrame()
            transformed = loader.transform_frame(frame, pipeline_name)
            transformed_counts[pipeline_name] = transformed.height
            logger.info("Transformed", pipeline=pipeline_name, row_count=transformed.height)

        session.commit()
        return transformed_counts
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def load(**context: Any) -> None:
    """
    Load stage:
    - Updates watermark for each entity based on current time.
    """
    session = _get_session()
    try:
        bind_context(
            dag_id=context.get("dag").dag_id if context.get("dag") else None,
            task_id=context.get("task_instance").task_id if context.get("task_instance") else None,
            run_id=context.get("run_id"),
        )

        settings = get_settings()
        loader = IncrementalETLLoader(session=session, settings=settings)
        pipelines = ["customers", "subscriptions", "invoices", "payments", "transactions"]
        new_watermark = datetime.utcnow()

        for pipeline_name in pipelines:
            loader.load_watermark(pipeline_name, watermark=new_watermark)
            logger.info("Watermark loaded", pipeline=pipeline_name, watermark=new_watermark.isoformat())

        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def generate_metrics(**context: Any) -> None:
    session = _get_session()
    try:
        bind_context(
            dag_id=context.get("dag").dag_id if context.get("dag") else None,
            task_id=context.get("task_instance").task_id if context.get("task_instance") else None,
            run_id=context.get("run_id"),
        )

        use_case = _build_metrics_use_case(session)
        metrics = use_case.execute(period_days=30)
        logger.info("Billing metrics generated", metrics=metrics.model_dump())

        run = ETLMetricRunModel(
            dag_id=context.get("dag").dag_id if context.get("dag") else "billing_etl_pipeline",
            pipeline_name="metrics",
            status="success",
            records_processed=1,
            summary=str(metrics.model_dump()),
        )
        session.add(run)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


settings = get_settings()

default_args = {
    "owner": "billing-etl",
    "depends_on_past": False,
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "on_failure_callback": notify_failure,
}

with DAG(
    dag_id="billing_etl_pipeline",
    default_args=default_args,
    description="Production billing ETL pipeline with generation, extraction, validation, transform, load, and metrics",
    schedule="0 */6 * * *",
    start_date=days_ago(1),
    catchup=False,
    tags=["billing", "etl", "airflow"],
    max_active_runs=1,
) as dag:
    generate_data_task = PythonOperator(
        task_id="generate_fake_data",
        python_callable=generate_fake_data,
        execution_timeout=timedelta(minutes=30),
    )

    extract_task = PythonOperator(
        task_id="extract",
        python_callable=extract,
        execution_timeout=timedelta(minutes=45),
    )

    validate_task = PythonOperator(
        task_id="validate",
        python_callable=validate,
        execution_timeout=timedelta(minutes=20),
    )

    transform_task = PythonOperator(
        task_id="transform",
        python_callable=transform,
        execution_timeout=timedelta(minutes=30),
    )

    load_task = PythonOperator(
        task_id="load",
        python_callable=load,
        execution_timeout=timedelta(minutes=30),
    )

    metrics_task = PythonOperator(
        task_id="generate_metrics",
        python_callable=generate_metrics,
        execution_timeout=timedelta(minutes=30),
    )

    generate_data_task >> extract_task >> validate_task >> transform_task >> load_task >> metrics_task
