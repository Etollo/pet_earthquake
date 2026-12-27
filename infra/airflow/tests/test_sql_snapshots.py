from helpers import SNAPSHOT_DIR, collect_sql_snapshots, normalize_sql, render_mart_sql


def test_sql_snapshots():
    actual = collect_sql_snapshots()
    expected_keys = {path.stem for path in SNAPSHOT_DIR.glob("*.sql")}
    assert set(actual) == expected_keys

    for key, actual_sql in actual.items():
        expected_sql = (SNAPSHOT_DIR / f"{key}.sql").read_text(encoding="utf-8")
        assert actual_sql == expected_sql.strip(), f"SQL changed for {key}"


def test_avg_drop_after_has_single_date():
    sql = normalize_sql(
        render_mart_sql(
            "earthquake_fct_avg_day_earthquake",
            "drop_stg_table_after",
        )
    )
    assert sql == 'DROP TABLE IF EXISTS stg."tmp_fct_avg_day_earthquake_2026-03-01"'
    assert "2026-03-012026-03-01" not in sql
