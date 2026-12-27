import logging
from pathlib import Path

import duckdb
import pendulum
from airflow import DAG
from airflow.models import Variable
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import PythonOperator
from airflow.sensors.external_task import ExternalTaskSensor

from lib.utils.read_yaml import read_yaml
from lib.utils.sql import render_sql
from lib.utils.util import get_dates

# Конфигурация DAG
OWNER = "ekharitonov"
DAG_ID = "earthquake_raw_from_s3_to_pg"

# S3
ACCESS_KEY = Variable.get("access_key")
SECRET_KEY = Variable.get("secret_key")

# DuckDB
PASSWORD = Variable.get("pg_password")

DESCRIPTION = "Данные о землетрясениях"

MAPPING = read_yaml(Path(__file__).resolve().parent / f"{DAG_ID}_mapping.yml")

args = {
    "owner": OWNER,
    "start_date": pendulum.datetime(2026, 3, 1, tz="Europe/Moscow"),
    "catchup": True,
    "retries": 3,
    "retry_delay": pendulum.duration(hours=1),
}


def get_and_transfer_raw_data_to_ods_pg(**context):
    """"""

    start_date, end_date = get_dates(**context)
    logging.info(f"💻 Start load for dates: {start_date}/{end_date}")
    con = duckdb.connect()

    sql = render_sql(
        f"{DAG_ID}/sql/get_and_transfer_raw_data_to_ods_pg.sql",
        params=MAPPING,
        start_date=start_date,
        end_date=end_date,
        access_key=ACCESS_KEY,
        secret_key=SECRET_KEY,
        password=PASSWORD,
    )
    con.sql(sql)

    con.close()
    logging.info(f"✅ Download for date success: {start_date}")


with DAG(
    dag_id=DAG_ID,
    schedule_interval="0 5 * * *",
    default_args=args,
    tags=["minio", "s3", "ods", "pg"],
    description=DESCRIPTION,
    params=MAPPING,
    concurrency=1,
    max_active_tasks=1,
    max_active_runs=1,
) as dag:
    dag.doc_md = DESCRIPTION

    start = EmptyOperator(
        task_id="start",
    )

    sensor_on_raw_layer = ExternalTaskSensor(
        task_id="sensor_on_raw_layer",
        external_dag_id="earthquake_raw_from_api_to_s3",
        allowed_states=["success"],
        mode="reschedule",
        timeout=360000,  # длительность работы сенсора
        poke_interval=60,  # частота проверки
    )

    get_and_transfer_raw_data_to_ods_pg = PythonOperator(
        task_id="get_and_transfer_raw_data_to_ods_pg",
        python_callable=get_and_transfer_raw_data_to_ods_pg,
    )

    end = EmptyOperator(
        task_id="end",
    )

    start >> sensor_on_raw_layer >> get_and_transfer_raw_data_to_ods_pg >> end
