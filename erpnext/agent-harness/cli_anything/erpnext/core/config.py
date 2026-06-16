from __future__ import annotations

import json
import os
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
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        handle = path.open("r+", encoding="utf-8")
    except FileNotFoundError:
        handle = path.open("w+", encoding="utf-8")
    with handle:
        locked = False
        try:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            locked = True
        except (ImportError, OSError):
            locked = False
        try:
            handle.seek(0)
            handle.truncate()
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.flush()
        finally:
            if locked:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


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
        data["cookies"] = {"sid": "***"} if "sid" in data["cookies"] else {}
    return data


class ConfigStore:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else default_config_path()

    def load(self) -> CliConfig:
        if not self.path.exists():
            return CliConfig(profiles={"local": Profile(name="local", url=DEFAULT_URL)})
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        profiles = {
            name: Profile(**profile_data)
            for name, profile_data in raw.get("profiles", {}).items()
        }
        if "local" not in profiles:
            profiles["local"] = Profile(name="local", url=DEFAULT_URL)
        return CliConfig(active_profile=raw.get("active_profile", "local"), profiles=profiles)

    def save(self, config: CliConfig) -> None:
        data = {
            "active_profile": config.active_profile,
            "profiles": {name: asdict(profile) for name, profile in config.profiles.items()},
        }
        _locked_save_json(self.path, data)
