from lib.utils.read_yaml import read_yaml


def test_read_yaml(tmp_path):
    path = tmp_path / "mapping.yml"
    path.write_text("schema: stg\ntable: fct_test\n", encoding="utf-8")

    assert read_yaml(path) == {"schema": "stg", "table": "fct_test"}
