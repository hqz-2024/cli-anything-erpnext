from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json_arg(value: str | None) -> Any:
    if value is None:
        return None
    candidate = Path(value)
    try:
        exists = candidate.exists()
    except OSError as exc:
        raise ValueError(f"Cannot inspect JSON path: {candidate}") from exc

    if exists:
        if not candidate.is_file():
            raise ValueError(f"JSON path is not a file: {candidate}")
        try:
            text = candidate.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise ValueError(f"Cannot read JSON file: {candidate}") from exc
    elif candidate.suffix.lower() == ".json":
        raise ValueError(f"JSON file not found: {candidate}")
    else:
        text = value

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc.msg}") from exc
