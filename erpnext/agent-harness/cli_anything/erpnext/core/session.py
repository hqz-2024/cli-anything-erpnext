from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from cli_anything.erpnext.core.config import _load_json_file, _locked_save_json


@dataclass
class ReplState:
    active_profile: str = "local"
    default_doctype: str | None = None
    default_docname: str | None = None
    last_result: dict[str, Any] = field(default_factory=dict)
    last_error: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, path: str | Path) -> "ReplState":
        raw = _load_json_file(path)
        if raw is None:
            return cls()
        return cls(**raw)

    def save(self, path: str | Path) -> None:
        _locked_save_json(Path(path), asdict(self))
