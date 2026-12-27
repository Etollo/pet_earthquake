from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path
from unittest.mock import patch

import pendulum
from jinja2 import Environment, FileSystemLoader

DAGS_ROOT = Path("/opt/airflow/dags")
SNAPSHOT_DIR = Path(__file__).resolve().parent / "snapshots"

if str(DAGS_ROOT) not in sys.path:
    sys.path.insert(0, str(DAGS_ROOT))

FAKE_VARIABLES = {
    "access_key": "test-access-key",
    "secret_key": "test-secret-key",
    "pg_password": "test-pg-password",
}

MART_TASKS = [
    "drop_stg_table_before",
    "create_stg_table",
    "drop_from_target_table",
    "insert_into_target_table",
    "drop_stg_table_after",
]

MART_DAGS = {
    "earthquake_fct_avg_day_earthquake": MART_TASKS,
    "earthquake_fct_count_day_earthquake": MART_TASKS,
}

RAW_DAGS = {
    "earthquake_raw_from_api_to_s3": "get_and_transfer_api_data_to_s3",
    "earthquake_raw_from_s3_to_pg": "get_and_transfer_raw_data_to_ods_pg",
}


def normalize_sql(sql: str) -> str:
    return re.sub(r"\s+", " ", sql).strip()


def find_dag_file(dag_id: str) -> Path:
    matches = list(DAGS_ROOT.rglob(f"{dag_id}.py"))
    if not matches:
        raise FileNotFoundError(f"DAG file not found for {dag_id} in {DAGS_ROOT}")
    return matches[0]


def load_dag_module(dag_id: str):
    path = find_dag_file(dag_id)
    spec = importlib.util.spec_from_file_location(f"_test_{dag_id}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load DAG module: {path}")
    module = importlib.util.module_from_spec(spec)
    with patch(
        "airflow.models.Variable.get",
        side_effect=lambda key, *args, **kwargs: FAKE_VARIABLES[key],
    ):
        spec.loader.exec_module(module)
    return module


def _template_context(dag, operator) -> dict:
    params = {}
    if getattr(dag, "params", None):
        params.update(dag.params)
    if getattr(operator, "params", None):
        params.update(operator.params)
    return {
        "params": params,
        "data_interval_start": pendulum.datetime(2026, 3, 1, tz="UTC"),
        "data_interval_end": pendulum.datetime(2026, 3, 2, tz="UTC"),
        "ds": "2026-03-01",
    }


def render_mart_sql(dag_id: str, task_id: str) -> str:
    module = load_dag_module(dag_id)
    dag = module.dag
    operator = dag.get_task(task_id)
    sql = operator.sql

    searchpaths = list(getattr(dag, "template_searchpath", []) or [])
    if not searchpaths:
        searchpaths = [str(DAGS_ROOT)]

    content = None
    if isinstance(sql, str) and sql.endswith(".sql") and "\n" not in sql:
        for searchpath in searchpaths:
            candidate = Path(searchpath) / sql
            if candidate.is_file():
                content = candidate.read_text(encoding="utf-8")
                break
    if content is None:
        content = sql

    env = Environment(
        loader=FileSystemLoader([str(path) for path in searchpaths]),
        autoescape=False,
    )
    return env.from_string(content).render(**_template_context(dag, operator))


class FakeDuckDBConnection:
    def __init__(self):
        self.sql_text = None
        self.closed = False

    def sql(self, query, *args, **kwargs):
        self.sql_text = query

    def close(self):
        self.closed = True


def capture_raw_sql(dag_id: str) -> str:
    module = load_dag_module(dag_id)
    task_id = RAW_DAGS[dag_id]
    callable_fn = module.dag.get_task(task_id).python_callable
    connection = FakeDuckDBConnection()
    context = {
        "data_interval_start": pendulum.datetime(2026, 3, 1, tz="UTC"),
        "data_interval_end": pendulum.datetime(2026, 3, 2, tz="UTC"),
    }
    with patch.object(module.duckdb, "connect", return_value=connection):
        callable_fn(**context)
    assert connection.closed
    assert connection.sql_text is not None
    return connection.sql_text


def collect_sql_snapshots() -> dict[str, str]:
    result = {}
    for dag_id, tasks in MART_DAGS.items():
        for task_id in tasks:
            key = f"{dag_id}__{task_id}"
            result[key] = normalize_sql(render_mart_sql(dag_id, task_id))
    for dag_id, task_id in RAW_DAGS.items():
        key = f"{dag_id}__{task_id}"
        result[key] = normalize_sql(capture_raw_sql(dag_id))
    return result
