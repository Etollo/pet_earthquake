from pathlib import Path
from typing import Any

import yaml


def read_yaml(path: str | Path) -> dict[str, Any]:
    """Read a YAML mapping from disk."""
    with Path(path).open(encoding="utf-8") as file:
        data = yaml.safe_load(file)
    return data or {}
