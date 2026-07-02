"""Billing ETL incremental pipeline DAG."""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

PIPELINES = ["customers", "subscriptions", "invoices", "payments", "transactions"]


def run_pipeline(pipeline_name: str) -> None:
    from billing_etl.application.use_cases.run_etl import RunIncrementalETLUseCase
    from billing_etl.infrastructure.config.settings import get_settings
    from billing_etl.infrastructure.database.session import get_session_factory
    from billing_etl.infrastructure.etl.incremental_loader import IncrementalETLLoader

    settings = get_settings()
    session = get_session_factory(settings)()
    try:
        loader = IncrementalETLLoader(session=session, settings=settings)
        use_case = RunIncrementalETLUseCase(loader)
        result = use_case.execute(pipeline_name)
        print(
            f"Pipeline {result.pipeline_name} processed {result.records_processed} "
            f"records at watermark {result.watermark.isoformat()}"
        )
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


default_args = {
    "owner": "billing-etl",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="billing_etl_incremental",
    default_args=default_args,
    description="Incremental ETL for billing domain entities",
    schedule="@hourly",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["billing", "etl"],
) as dag:
    previous_task = None
    for pipeline in PIPELINES:
        task = PythonOperator(
            task_id=f"etl_{pipeline}",
            python_callable=run_pipeline,
            op_kwargs={"pipeline_name": pipeline},
        )
        if previous_task:
            previous_task >> task
        previous_task = task
