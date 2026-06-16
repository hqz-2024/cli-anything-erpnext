from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json_arg(value: str | None) -> Any:
    if value is None:
        return None
    candidate = Path(value)
    text = candidate.read_text(encoding="utf-8") if candidate.exists() else value
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc.msg}") from exc
