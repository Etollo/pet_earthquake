from pathlib import Path

import pytest

from helpers import DAGS_ROOT, MART_DAGS, RAW_DAGS, load_dag_module
from lib.utils.read_yaml import read_yaml

ALL_DAGS = {
    **MART_DAGS,
    **{dag_id: [task_id] for dag_id, task_id in RAW_DAGS.items()},
}

EXPECTED_MAPPING_KEYS = {
    "earthquake_fct_avg_day_earthquake": {
        "source_schema",
        "source_table",
        "stg_schema",
        "target_schema",
        "target_table",
        "tmp_table_prefix",
        "aggregation",
    },
    "earthquake_fct_count_day_earthquake": {
        "source_schema",
        "source_table",
        "stg_schema",
        "target_schema",
        "target_table",
        "tmp_table_prefix",
        "aggregation",
    },
    "earthquake_raw_from_api_to_s3": {
        "layer",
        "source",
        "s3_bucket",
        "s3_endpoint",
        "api_url",
    },
    "earthquake_raw_from_s3_to_pg": {
        "layer",
        "source",
        "s3_bucket",
        "s3_endpoint",
        "dwh_host",
        "dwh_port",
        "dwh_database",
        "dwh_user",
        "target_schema",
        "target_table",
    },
}


def test_dag_directories_and_files():
    for dag_id in ALL_DAGS:
        dag_dir = DAGS_ROOT / dag_id
        assert dag_dir.is_dir()
        assert (dag_dir / f"{dag_id}.py").is_file()
        assert (dag_dir / f"{dag_id}_mapping.yml").is_file()
        assert (dag_dir / "sql").is_dir()


def test_mapping_files():
    for dag_id, expected_keys in EXPECTED_MAPPING_KEYS.items():
        mapping = read_yaml(DAGS_ROOT / dag_id / f"{dag_id}_mapping.yml")
        assert expected_keys.issubset(mapping.keys())


def test_dags_have_no_inline_sql():
    forbidden_fragments = [
        "SET TIMEZONE",
        "CREATE SECRET",
        "DROP TABLE",
        "CREATE TABLE",
        "INSERT INTO",
        "read_csv_auto",
    ]
    for dag_id in ALL_DAGS:
        source = (DAGS_ROOT / dag_id / f"{dag_id}.py").read_text(encoding="utf-8")
        for fragment in forbidden_fragments:
            assert fragment not in source, f"{fragment!r} found in {dag_id}.py"


@pytest.mark.parametrize("dag_id", sorted(ALL_DAGS))
def test_every_dag_reads_its_mapping(dag_id):
    module = load_dag_module(dag_id)
    expected = read_yaml(DAGS_ROOT / dag_id / f"{dag_id}_mapping.yml")
    assert dict(module.dag.params) == expected
