import logging
from pathlib import Path

import duckdb
import pendulum
from airflow import DAG
from airflow.models import Variable
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import PythonOperator

from lib.utils.read_yaml import read_yaml
from lib.utils.sql import render_sql
from lib.utils.util import get_dates

# Конфигурация DAG
OWNER = "ekharitonov"
DAG_ID = "earthquake_raw_from_api_to_s3"

# S3
ACCESS_KEY = Variable.get("access_key")
SECRET_KEY = Variable.get("secret_key")

DESCRIPTION = "Данные о землетрясениях"

MAPPING = read_yaml(Path(__file__).resolve().parent / f"{DAG_ID}_mapping.yml")

args = {
    "owner": OWNER,
    "start_date": pendulum.datetime(2026, 3, 1, tz="Europe/Moscow"),
    "catchup": True,
    "retries": 3,
    "retry_delay": pendulum.duration(hours=1),
}


def get_and_transfer_api_data_to_s3(**context):
    """"""

    start_date, end_date = get_dates(**context)
    logging.info(f"💻 Start load for dates: {start_date}/{end_date}")
    con = duckdb.connect()

    sql = render_sql(
        f"{DAG_ID}/sql/get_and_transfer_api_data_to_s3.sql",
        params=MAPPING,
        start_date=start_date,
        end_date=end_date,
        access_key=ACCESS_KEY,
        secret_key=SECRET_KEY,
    )
    con.sql(sql)

    con.close()
    logging.info(f"✅ Download for date success: {start_date}")


with DAG(
    dag_id=DAG_ID,
    schedule_interval="0 5 * * *",
    default_args=args,
    tags=["minio", "s3", "raw"],
    description=DESCRIPTION,
    params=MAPPING,
    concurrency=1,
    max_active_runs=1,
    max_active_tasks=1,
) as dag:
    dag.doc_md = DESCRIPTION

    start = EmptyOperator(
        task_id="start",
    )

    get_and_transfer_api_data_to_s3 = PythonOperator(
        task_id="get_and_transfer_api_data_to_s3",
        python_callable=get_and_transfer_api_data_to_s3,
    )

    end = EmptyOperator(
        task_id="end",
    )

    start >> get_and_transfer_api_data_to_s3 >> end
