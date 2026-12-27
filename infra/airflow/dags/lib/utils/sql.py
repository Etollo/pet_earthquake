from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

DAGS_ROOT = Path(__file__).resolve().parents[2]

_SQL_ENV = Environment(
    loader=FileSystemLoader(str(DAGS_ROOT)),
    autoescape=False,
    undefined=StrictUndefined,
)


def render_sql(relative_path: str, **context: object) -> str:
    """Render a SQL file from the Airflow DAGs directory with Jinja."""
    return _SQL_ENV.get_template(relative_path).render(**context)
