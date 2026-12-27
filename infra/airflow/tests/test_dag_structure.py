from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.sensors.external_task import ExternalTaskSensor

from helpers import MART_DAGS, RAW_DAGS, load_dag_module


EXPECTED_CHAINS = {
    "earthquake_raw_from_api_to_s3": [
        "start",
        "get_and_transfer_api_data_to_s3",
        "end",
    ],
    "earthquake_raw_from_s3_to_pg": [
        "start",
        "sensor_on_raw_layer",
        "get_and_transfer_raw_data_to_ods_pg",
        "end",
    ],
    "earthquake_fct_avg_day_earthquake": [
        "start",
        "sensor_on_raw_layer",
        "drop_stg_table_before",
        "create_stg_table",
        "drop_from_target_table",
        "insert_into_target_table",
        "drop_stg_table_after",
        "end",
    ],
    "earthquake_fct_count_day_earthquake": [
        "start",
        "sensor_on_raw_layer",
        "drop_stg_table_before",
        "create_stg_table",
        "drop_from_target_table",
        "insert_into_target_table",
        "drop_stg_table_after",
        "end",
    ],
}


def _dag(dag_id: str):
    return load_dag_module(dag_id).dag


def test_task_chains():
    for dag_id, chain in EXPECTED_CHAINS.items():
        dag = _dag(dag_id)
        assert set(chain).issubset(set(dag.task_ids))
        for upstream, downstream in zip(chain, chain[1:]):
            assert dag.get_task(upstream).downstream_task_ids == {downstream}


def test_external_task_sensors():
    expected = {
        "earthquake_raw_from_s3_to_pg": "earthquake_raw_from_api_to_s3",
        "earthquake_fct_avg_day_earthquake": "earthquake_raw_from_s3_to_pg",
        "earthquake_fct_count_day_earthquake": "earthquake_raw_from_s3_to_pg",
    }
    for dag_id, external_dag_id in expected.items():
        dag = _dag(dag_id)
        sensor = dag.get_task("sensor_on_raw_layer")
        assert isinstance(sensor, ExternalTaskSensor)
        assert sensor.external_dag_id == external_dag_id
        assert sensor.allowed_states == ["success"]
        assert sensor.mode == "reschedule"


def test_mart_sql_options():
    for dag_id in MART_DAGS:
        dag = _dag(dag_id)
        for task_id in MART_DAGS[dag_id]:
            operator = dag.get_task(task_id)
            assert isinstance(operator, SQLExecuteQueryOperator)
            assert operator.conn_id == "dwh_postgres"
            assert operator.autocommit is True
