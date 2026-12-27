from helpers import SNAPSHOT_DIR, collect_sql_snapshots


def main():
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    for key, sql in sorted(collect_sql_snapshots().items()):
        (SNAPSHOT_DIR / f"{key}.sql").write_text(sql + "\n", encoding="utf-8")
        print(f"updated {key}")


if __name__ == "__main__":
    main()
