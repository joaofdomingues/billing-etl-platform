from __future__ import annotations

import importlib.util
from pathlib import Path


def test_airflow_dag_is_loaded() -> None:
    dag_path = Path("airflow/dags/billing_etl_dag.py")
    spec = importlib.util.spec_from_file_location("billing_etl_airflow_dag", dag_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    assert hasattr(module, "dag")
    assert module.dag.dag_id == "billing_etl_pipeline"
