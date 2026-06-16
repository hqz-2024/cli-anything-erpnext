from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_URL = "http://localhost:8090"


@dataclass
class Profile:
    name: str
    url: str
    auth_type: str = "session"
    user: str | None = None
    cookies: dict[str, str] = field(default_factory=dict)
    api_key: str | None = None
    api_secret: str | None = None


@dataclass
class CliConfig:
    active_profile: str = "local"
    profiles: dict[str, Profile] = field(default_factory=dict)


def _locked_save_json(path: Path, data: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
        temp_path = None
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()


def _load_json_file(path: str | Path) -> dict[str, Any] | None:
    p = Path(path)
    if not p.exists():
        return None
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if not text.strip():
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def default_config_path() -> Path:
    base = os.environ.get("ERPNEXT_CLI_HOME")
    if base:
        return Path(base) / "config.json"
    return Path.home() / ".erpnext-cli" / "config.json"


def redact_profile(profile: Profile) -> dict[str, Any]:
    data = asdict(profile)
    if data.get("api_key"):
        data["api_key"] = data["api_key"][:1] + "***"
    if data.get("api_secret"):
        data["api_secret"] = "***"
    if data.get("cookies"):
        data["cookies"] = {name: "***" for name in data["cookies"]}
    return data


class ConfigStore:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else default_config_path()

    def load(self) -> CliConfig:
        raw = _load_json_file(self.path)
        if raw is None:
            return CliConfig(profiles={"local": Profile(name="local", url=DEFAULT_URL)})
        profiles = {
            name: Profile(**profile_data)
            for name, profile_data in raw.get("profiles", {}).items()
        }
        if "local" not in profiles:
            profiles["local"] = Profile(name="local", url=DEFAULT_URL)
        active_profile = raw.get("active_profile", "local")
        if active_profile not in profiles:
            active_profile = "local"
        return CliConfig(active_profile=active_profile, profiles=profiles)

    def save(self, config: CliConfig) -> None:
        data = {
            "active_profile": config.active_profile,
            "profiles": {name: asdict(profile) for name, profile in config.profiles.items()},
        }
        _locked_save_json(self.path, data)
