# ERPNext CLI-Anything Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `cli-anything-erpnext`, an installable Click CLI and default REPL that lets agents control local or remote ERPNext through real Frappe/ERPNext APIs.

**Architecture:** The CLI is a thin, typed wrapper around Frappe HTTP APIs. Core modules handle output envelopes, configuration, session state, HTTP transport, and ERPNext domains; Click command groups expose those modules with `--json` everywhere. Tests start with unit and subprocess coverage, then validate against the local Docker ERPNext at `http://localhost:8090`.

**Tech Stack:** Python 3.10+, Click, requests, prompt-toolkit, pytest, editable setuptools package under the PEP 420 `cli_anything.erpnext` namespace.

---

## Scope Check

The approved spec is broad but coherent as one CLI harness. The first implementation should deliver a working dynamic control layer for any DocType plus basic wrappers for auth, site, method, report, file, print, workflow, fixture, and REPL behavior. Hand-written ERPNext business shortcuts are out of scope.

## File Structure

Create and modify these files:

- Create `erpnext/agent-harness/setup.py`: package metadata, dependencies, and console script.
- Create `erpnext/agent-harness/ERPNEXT.md`: backend analysis and operating notes.
- Create `erpnext/agent-harness/cli_anything/erpnext/__init__.py`: package version.
- Create `erpnext/agent-harness/cli_anything/erpnext/__main__.py`: `python -m cli_anything.erpnext` entry.
- Create `erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py`: Click root and command groups.
- Create `erpnext/agent-harness/cli_anything/erpnext/README.md`: install, login, usage, and test guide.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/output.py`: JSON/human output envelopes.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/errors.py`: structured errors and Frappe error parsing.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/input.py`: inline/file JSON argument parsing.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/config.py`: profiles, active profile, secret redaction, locked saves.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/session.py`: REPL state persistence.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/api.py`: requests-based Frappe client.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/auth.py`: auth service functions.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/site.py`: status/version/app probes.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/doctype.py`: metadata functions.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/document.py`: generic document operations.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/methods.py`: whitelisted method calls.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/reports.py`: report list/run/export.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/files.py`: upload/attach/list/download/delete.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/printing.py`: print formats/html/pdf.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/workflow.py`: workflow actions/apply.
- Create `erpnext/agent-harness/cli_anything/erpnext/core/fixtures.py`: JSON fixture import/export.
- Create `erpnext/agent-harness/cli_anything/erpnext/utils/repl_skin.py`: copy from `C:\Users\bestarc\.agents\skills\cli-anything\repl_skin.py`.
- Create `erpnext/agent-harness/cli_anything/erpnext/skills/SKILL.md`: packaged skill copy.
- Create `skills/cli-anything-erpnext/SKILL.md`: canonical skill.
- Create `erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md`: test plan and results.
- Create `erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py`: unit tests.
- Create `erpnext/agent-harness/cli_anything/erpnext/tests/test_cli.py`: Click runner tests.
- Create `erpnext/agent-harness/cli_anything/erpnext/tests/test_full_e2e.py`: subprocess and real ERPNext tests.

Do not create `erpnext/agent-harness/cli_anything/__init__.py`.

## Task 1: Scaffold Package And First CLI Test

**Files:**
- Create: `erpnext/agent-harness/setup.py`
- Create: `erpnext/agent-harness/ERPNEXT.md`
- Create: `erpnext/agent-harness/cli_anything/erpnext/__init__.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/__main__.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/README.md`
- Create: `erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md`
- Create: `erpnext/agent-harness/cli_anything/erpnext/tests/test_full_e2e.py`

- [ ] **Step 1: Create the required test plan before test code**

Create `erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md` with this initial content:

```markdown
# cli-anything-erpnext Test Plan

## Test Inventory Plan

- `test_core.py`: unit tests for output, input parsing, errors, config, session, API client, and domain services.
- `test_cli.py`: Click runner tests for JSON command behavior and command group wiring.
- `test_full_e2e.py`: subprocess tests and real ERPNext tests against `http://localhost:8090`.

## Unit Test Plan

- `core.output`: success and error envelopes.
- `core.input`: inline JSON and file-based JSON parsing.
- `core.errors`: Frappe exception normalization and suggestions.
- `core.config`: default local profile, active profile, token redaction, locked JSON save.
- `core.session`: REPL state persistence.
- `core.api`: login, token auth, GET/POST routing, retry on transient lock errors.
- Domain modules: verify they call the expected Frappe methods and return normalized data.

## E2E Test Plan

- Verify installed command discovery with `_resolve_cli("cli-anything-erpnext")`.
- Verify `--help` and `--json site status`.
- Verify login, whoami, DocType schema, Customer create/read/update/delete against the local Docker ERPNext.
- Verify safe attachment flow with a small text file.

## Realistic Workflow Scenarios

### Customer Maintenance

Simulates an agent inspecting the Customer DocType, creating a test customer, updating it, attaching a note, and cleaning it up.

Operations chained:

1. Login as Administrator.
2. Run site status.
3. Fetch Customer schema.
4. Create a uniquely named Customer.
5. Read and update the Customer.
6. Attach a text file.
7. Delete the attachment and Customer.

Verified:

- CLI returns JSON envelopes.
- ERPNext returns the created document.
- The updated field is visible after read.
- Cleanup leaves no test document behind.
```

- [ ] **Step 2: Write the failing subprocess help test**

Create `erpnext/agent-harness/cli_anything/erpnext/tests/test_full_e2e.py`:

```python
import os
import shutil
import subprocess
import sys


def _resolve_cli(name: str) -> list[str]:
    force = os.environ.get("CLI_ANYTHING_FORCE_INSTALLED", "").strip() == "1"
    path = shutil.which(name)
    if path:
        print(f"[_resolve_cli] Using installed command: {path}")
        return [path]
    if force:
        raise RuntimeError(f"{name} not found in PATH. Install with: pip install -e .")
    module = name.replace("cli-anything-", "cli_anything.") + "." + name.split("-")[-1] + "_cli"
    print(f"[_resolve_cli] Falling back to: {sys.executable} -m {module}")
    return [sys.executable, "-m", module]


class TestCLISubprocess:
    CLI_BASE = _resolve_cli("cli-anything-erpnext")

    def run_cli(self, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            self.CLI_BASE + args,
            capture_output=True,
            text=True,
            check=check,
        )

    def test_help_displays_command_groups(self):
        result = self.run_cli(["--help"])

        assert result.returncode == 0
        assert "cli-anything-erpnext" in result.stdout
        assert "auth" in result.stdout
        assert "doctype" in result.stdout
        assert "doc" in result.stdout
```

- [ ] **Step 3: Run the test to verify it fails**

Run:

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -m pytest cli_anything/erpnext/tests/test_full_e2e.py::TestCLISubprocess::test_help_displays_command_groups -v
```

Expected: FAIL because `cli_anything.erpnext.erpnext_cli` or `cli-anything-erpnext` does not exist yet.

- [ ] **Step 4: Create the minimal package and CLI**

Create the package directories and files.

`setup.py`:

```python
from setuptools import find_namespace_packages, setup


setup(
    name="cli-anything-erpnext",
    version="0.1.0",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    include_package_data=True,
    package_data={"cli_anything.erpnext": ["skills/*.md"]},
    install_requires=[
        "click>=8.1.0",
        "prompt-toolkit>=3.0.0",
        "requests>=2.31.0",
    ],
    entry_points={
        "console_scripts": [
            "cli-anything-erpnext=cli_anything.erpnext.erpnext_cli:main",
        ],
    },
    python_requires=">=3.10",
)
```

`cli_anything/erpnext/__init__.py`:

```python
__version__ = "0.1.0"
```

`cli_anything/erpnext/__main__.py`:

```python
from cli_anything.erpnext.erpnext_cli import main


if __name__ == "__main__":
    main()
```

`cli_anything/erpnext/erpnext_cli.py`:

```python
import click

from cli_anything.erpnext import __version__


@click.group(invoke_without_command=True, help="cli-anything-erpnext: agent CLI for ERPNext")
@click.option("--json", "use_json", is_flag=True, help="Output machine-readable JSON.")
@click.pass_context
def cli(ctx: click.Context, use_json: bool) -> None:
    ctx.ensure_object(dict)
    ctx.obj["use_json"] = use_json
    if ctx.invoked_subcommand is None:
        click.echo("ERPNext REPL is not initialized yet. Run --help for commands.")


@cli.group()
def auth() -> None:
    """Authenticate and manage ERPNext profiles."""


@cli.group()
def site() -> None:
    """Inspect ERPNext site status."""


@cli.group()
def doctype() -> None:
    """Inspect ERPNext DocTypes and schemas."""


@cli.group()
def doc() -> None:
    """Create, read, update, and control ERPNext documents."""


@cli.group()
def method() -> None:
    """Call whitelisted Frappe methods."""


@cli.group()
def report() -> None:
    """Run and export ERPNext reports."""


@cli.group(name="file")
def file_group() -> None:
    """Upload, attach, list, download, and delete files."""


@cli.group(name="print")
def print_group() -> None:
    """Render ERPNext print formats."""


@cli.group()
def workflow() -> None:
    """Inspect and apply workflow actions."""


@cli.group()
def fixture() -> None:
    """Import and export JSON fixtures."""


@cli.command()
def repl() -> None:
    """Start the ERPNext REPL."""
    click.echo(f"cli-anything-erpnext {__version__}")


def main() -> None:
    cli(obj={})
```

`README.md`:

```markdown
# cli-anything-erpnext

Agent-oriented CLI harness for ERPNext and Frappe.

Install locally:

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
pip install -e .
```

Default local ERPNext target:

- URL: `http://localhost:8090`
- User: `Administrator`

Use `--json` for agent-readable output.
```

`ERPNEXT.md`:

```markdown
# ERPNext Harness Notes

This harness controls ERPNext through Frappe HTTP APIs instead of browser automation.

Local development site:

- URL: `http://localhost:8090`
- Compose project: `erpnext_cli`
- ERPNext image: `frappe/erpnext:v16.22.0`

Primary API surfaces:

- `/api/method/login`
- `/api/resource/<DocType>`
- `/api/method/frappe.client.*`
- `/api/method/frappe.desk.form.load.getdoctype`
- `/api/method/<dotted.path>`
```

- [ ] **Step 5: Install editable and verify the test passes**

Run:

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
pip install -e .
python -m pytest cli_anything/erpnext/tests/test_full_e2e.py::TestCLISubprocess::test_help_displays_command_groups -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

Run:

```powershell
git add erpnext/agent-harness
git commit -m "feat: scaffold erpnext cli harness"
```

## Task 2: Output, Input, And Error Core

**Files:**
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/__init__.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/output.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/input.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/errors.py`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py`

- [ ] **Step 1: Write failing unit tests**

Create `test_core.py` with these tests:

```python
import json

import pytest

from cli_anything.erpnext.core.errors import FrappeError, normalize_frappe_error
from cli_anything.erpnext.core.input import load_json_arg
from cli_anything.erpnext.core.output import error_envelope, success_envelope


def test_success_envelope_contains_agent_fields():
    result = success_envelope(
        command="doc.get",
        data={"name": "CUST-1"},
        profile="local",
        url="http://localhost:8090",
        meta={"doctype": "Customer"},
    )

    assert result == {
        "ok": True,
        "command": "doc.get",
        "profile": "local",
        "url": "http://localhost:8090",
        "data": {"name": "CUST-1"},
        "meta": {"doctype": "Customer"},
    }


def test_error_envelope_contains_suggestion():
    err = FrappeError(
        message="Missing required field: Customer Name",
        error_type="ValidationError",
        http_status=417,
        suggestion="Run: cli-anything-erpnext doctype required Customer --json",
    )

    result = error_envelope("doc.create", err, profile="local", url="http://localhost:8090")

    assert result["ok"] is False
    assert result["error"]["type"] == "ValidationError"
    assert result["error"]["http_status"] == 417
    assert "doctype required Customer" in result["error"]["suggestion"]


def test_load_json_arg_reads_inline_json():
    assert load_json_arg('{"doctype": "Customer", "customer_name": "Acme"}') == {
        "doctype": "Customer",
        "customer_name": "Acme",
    }


def test_load_json_arg_reads_file(tmp_path):
    path = tmp_path / "payload.json"
    path.write_text(json.dumps({"doctype": "Customer"}), encoding="utf-8")

    assert load_json_arg(str(path)) == {"doctype": "Customer"}


def test_load_json_arg_raises_clear_error_for_invalid_json():
    with pytest.raises(ValueError, match="Invalid JSON"):
        load_json_arg("{bad json")


def test_normalize_frappe_error_extracts_exception_type_and_message():
    payload = {
        "exception": "frappe.exceptions.ValidationError: Missing required field",
        "exc_type": "ValidationError",
        "_server_messages": "[\"{\\\"message\\\": \\\"Missing required field\\\"}\"]",
    }

    err = normalize_frappe_error(payload, http_status=417, command="doc.create")

    assert err.error_type == "ValidationError"
    assert err.http_status == 417
    assert "Missing required field" in err.message
    assert "doctype required" in err.suggestion
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: FAIL because `core.output`, `core.input`, and `core.errors` are missing.

- [ ] **Step 3: Write minimal core modules**

Create `core/__init__.py`:

```python
"""Core helpers for cli-anything-erpnext."""
```

Create `core/errors.py`:

```python
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class FrappeError(Exception):
    message: str
    error_type: str = "FrappeError"
    http_status: int | None = None
    suggestion: str | None = None

    def __str__(self) -> str:
        return self.message


def _message_from_server_messages(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        outer = json.loads(raw)
        if not outer:
            return None
        inner = json.loads(outer[0])
        message = inner.get("message")
        return str(message) if message else None
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def suggestion_for(error_type: str, message: str, command: str | None = None) -> str | None:
    lower = message.lower()
    if "required" in lower or error_type == "ValidationError":
        return "Run: cli-anything-erpnext doctype required <DocType> --json"
    if "permission" in lower or error_type in {"PermissionError", "AuthenticationError"}:
        return "Run: cli-anything-erpnext auth whoami --json and inspect roles or document permissions."
    if "does not exist" in lower:
        return "Run: cli-anything-erpnext doctype list --json or doc list <DocType> --json."
    if "record has changed" in lower or "deadlock" in lower:
        return "Retry the command; cli-anything-erpnext automatically retries transient lock conflicts."
    return None


def normalize_frappe_error(payload: dict[str, Any], http_status: int | None, command: str | None = None) -> FrappeError:
    error_type = str(payload.get("exc_type") or payload.get("exception") or "FrappeError")
    if "." in error_type:
        error_type = error_type.rsplit(".", 1)[-1].split(":", 1)[0]
    message = _message_from_server_messages(payload.get("_server_messages"))
    if not message:
        message = str(payload.get("message") or payload.get("exception") or "ERPNext request failed")
    return FrappeError(
        message=message,
        error_type=error_type,
        http_status=http_status,
        suggestion=suggestion_for(error_type, message, command),
    )
```

Create `core/output.py`:

```python
from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.errors import FrappeError


def success_envelope(
    command: str,
    data: Any,
    profile: str | None = None,
    url: str | None = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "ok": True,
        "command": command,
        "profile": profile,
        "url": url,
        "data": data,
        "meta": meta or {},
    }


def error_envelope(
    command: str,
    error: FrappeError,
    profile: str | None = None,
    url: str | None = None,
) -> dict[str, Any]:
    return {
        "ok": False,
        "command": command,
        "profile": profile,
        "url": url,
        "error": {
            "type": error.error_type,
            "http_status": error.http_status,
            "message": error.message,
            "suggestion": error.suggestion,
        },
    }
```

Create `core/input.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/core erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py
git commit -m "feat: add erpnext core output and error helpers"
```

## Task 3: Profiles And Session Persistence

**Files:**
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/config.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/session.py`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py`

- [ ] **Step 1: Add failing config and session tests**

Append to `test_core.py`:

```python
from cli_anything.erpnext.core.config import ConfigStore, Profile, redact_profile
from cli_anything.erpnext.core.session import ReplState


def test_config_store_creates_default_local_profile(tmp_path):
    store = ConfigStore(tmp_path / "config.json")
    config = store.load()

    assert config.active_profile == "local"
    assert config.profiles["local"].url == "http://localhost:8090"


def test_config_store_saves_and_loads_token_profile(tmp_path):
    store = ConfigStore(tmp_path / "config.json")
    config = store.load()
    config.profiles["remote"] = Profile(
        name="remote",
        url="https://erp.example.test",
        auth_type="token",
        api_key="key",
        api_secret="secret",
    )
    config.active_profile = "remote"
    store.save(config)

    loaded = store.load()

    assert loaded.active_profile == "remote"
    assert loaded.profiles["remote"].api_key == "key"
    assert loaded.profiles["remote"].api_secret == "secret"


def test_redact_profile_hides_secrets():
    profile = Profile(
        name="remote",
        url="https://erp.example.test",
        auth_type="token",
        api_key="key",
        api_secret="secret",
    )

    redacted = redact_profile(profile)

    assert redacted["api_key"] == "k***"
    assert redacted["api_secret"] == "***"


def test_repl_state_round_trip(tmp_path):
    path = tmp_path / "session.json"
    state = ReplState(active_profile="local", default_doctype="Customer", default_docname="CUST-1")
    state.save(path)

    loaded = ReplState.load(path)

    assert loaded.active_profile == "local"
    assert loaded.default_doctype == "Customer"
    assert loaded.default_docname == "CUST-1"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: FAIL because config/session modules are missing.

- [ ] **Step 3: Write persistence modules**

Create `core/config.py`:

```python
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
```

Create `core/session.py`:

```python
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from cli_anything.erpnext.core.config import _locked_save_json


@dataclass
class ReplState:
    active_profile: str = "local"
    default_doctype: str | None = None
    default_docname: str | None = None
    last_result: dict[str, Any] = field(default_factory=dict)
    last_error: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, path: str | Path) -> "ReplState":
        p = Path(path)
        if not p.exists():
            return cls()
        return cls(**json.loads(p.read_text(encoding="utf-8")))

    def save(self, path: str | Path) -> None:
        _locked_save_json(Path(path), asdict(self))
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/core/config.py erpnext/agent-harness/cli_anything/erpnext/core/session.py erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py
git commit -m "feat: add erpnext profile and repl state storage"
```

## Task 4: HTTP API Client, Auth, And Site Services

**Files:**
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/api.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/auth.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/site.py`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py`

- [ ] **Step 1: Add failing API tests**

Append to `test_core.py`:

```python
from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.auth import login, whoami
from cli_anything.erpnext.core.site import site_status


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text or json.dumps(self._payload)
        self.cookies = {"sid": "abc"}
        self.headers = {"content-type": "application/json"}
        self.content = self.text.encode("utf-8")

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.headers = {}
        self.cookies = {}

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return self.responses.pop(0)


def test_api_client_gets_resource_with_json_query():
    session = FakeSession([FakeResponse(payload={"data": [{"name": "Customer"}]})])
    client = ApiClient("http://localhost:8090", session=session)

    result = client.get_resource("DocType", params={"fields": ["name"]})

    assert result == {"data": [{"name": "Customer"}]}
    method, url, kwargs = session.calls[0]
    assert method == "GET"
    assert url == "http://localhost:8090/api/resource/DocType"
    assert kwargs["params"]["fields"] == "[\"name\"]"


def test_api_client_raises_structured_error():
    session = FakeSession([FakeResponse(status_code=403, payload={"exc_type": "PermissionError", "message": "Forbidden"})])
    client = ApiClient("http://localhost:8090", session=session)

    with pytest.raises(FrappeError) as err:
        client.method("frappe.auth.get_logged_user")

    assert err.value.error_type == "PermissionError"
    assert err.value.http_status == 403


def test_api_client_retries_transient_lock_error():
    session = FakeSession([
        FakeResponse(status_code=500, payload={"exc_type": "QueryDeadlockError", "exception": "Record has changed since last read"}),
        FakeResponse(payload={"message": "ok"}),
    ])
    client = ApiClient("http://localhost:8090", session=session, retry_sleep=0)

    assert client.method("ping") == {"message": "ok"}
    assert len(session.calls) == 2


def test_login_updates_profile_with_cookies():
    session = FakeSession([FakeResponse(payload={"message": "Logged In", "full_name": "Administrator"})])
    client = ApiClient("http://localhost:8090", session=session)
    profile = Profile(name="local", url="http://localhost:8090")

    updated = login(client, profile, "Administrator", "admin")

    assert updated.user == "Administrator"
    assert updated.cookies["sid"] == "abc"


def test_whoami_returns_logged_user():
    session = FakeSession([FakeResponse(payload={"message": "Administrator"})])
    client = ApiClient("http://localhost:8090", session=session)

    assert whoami(client) == "Administrator"


def test_site_status_uses_ping_and_whoami():
    session = FakeSession([
        FakeResponse(payload={"message": "pong"}),
        FakeResponse(payload={"message": "Administrator"}),
    ])
    client = ApiClient("http://localhost:8090", session=session)

    result = site_status(client)

    assert result["reachable"] is True
    assert result["user"] == "Administrator"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: FAIL because `api`, `auth`, and `site` are missing.

- [ ] **Step 3: Write the API client and services**

Create `core/api.py`:

```python
from __future__ import annotations

import json
import time
from typing import Any
from urllib.parse import urljoin

import requests

from cli_anything.erpnext.core.config import Profile
from cli_anything.erpnext.core.errors import FrappeError, normalize_frappe_error


TRANSIENT_TYPES = {"QueryDeadlockError", "DeadlockError", "TimestampMismatchError"}


class ApiClient:
    def __init__(
        self,
        base_url: str,
        profile: Profile | None = None,
        session: requests.Session | None = None,
        retry_attempts: int = 3,
        retry_sleep: float = 0.25,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.session = session or requests.Session()
        self.retry_attempts = retry_attempts
        self.retry_sleep = retry_sleep
        if profile:
            self.apply_profile(profile)

    def apply_profile(self, profile: Profile) -> None:
        if profile.auth_type == "token" and profile.api_key and profile.api_secret:
            self.session.headers.update({"Authorization": f"token {profile.api_key}:{profile.api_secret}"})
        if profile.cookies:
            self.session.cookies.update(profile.cookies)

    def _url(self, path: str) -> str:
        return urljoin(self.base_url, path.lstrip("/"))

    def _json_params(self, params: dict[str, Any] | None) -> dict[str, Any]:
        encoded: dict[str, Any] = {}
        for key, value in (params or {}).items():
            if isinstance(value, (dict, list)):
                encoded[key] = json.dumps(value, separators=(",", ":"))
            elif value is not None:
                encoded[key] = value
        return encoded

    def request(self, method: str, path: str, command: str | None = None, **kwargs: Any) -> Any:
        params = kwargs.pop("params", None)
        if params:
            kwargs["params"] = self._json_params(params)
        last_error: FrappeError | None = None
        for attempt in range(self.retry_attempts):
            response = self.session.request(method, self._url(path), **kwargs)
            try:
                payload = response.json()
            except ValueError:
                payload = {"message": response.text}
            if 200 <= response.status_code < 300 and "exception" not in payload and "exc_type" not in payload:
                return payload
            last_error = normalize_frappe_error(payload, response.status_code, command)
            if last_error.error_type in TRANSIENT_TYPES and attempt + 1 < self.retry_attempts:
                time.sleep(self.retry_sleep)
                continue
            raise last_error
        if last_error:
            raise last_error
        raise FrappeError("ERPNext request failed", http_status=None)

    def method(self, dotted_path: str, args: dict[str, Any] | None = None, http_method: str = "GET") -> Any:
        if http_method.upper() == "GET":
            return self.request("GET", f"/api/method/{dotted_path}", command=f"method.{dotted_path}", params=args)
        return self.request("POST", f"/api/method/{dotted_path}", command=f"method.{dotted_path}", data=args or {})

    def get_resource(self, doctype: str, name: str | None = None, params: dict[str, Any] | None = None) -> Any:
        suffix = f"/{name}" if name else ""
        return self.request("GET", f"/api/resource/{doctype}{suffix}", command=f"resource.{doctype}", params=params)

    def post_resource(self, doctype: str, data: dict[str, Any]) -> Any:
        return self.request("POST", f"/api/resource/{doctype}", command=f"resource.{doctype}.create", json=data)
```

Create `core/auth.py`:

```python
from __future__ import annotations

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.config import Profile


def login(client: ApiClient, profile: Profile, user: str, password: str) -> Profile:
    client.request("POST", "/api/method/login", command="auth.login", data={"usr": user, "pwd": password})
    profile.user = user
    profile.auth_type = "session"
    profile.cookies = dict(client.session.cookies)
    return profile


def logout(client: ApiClient) -> dict:
    return client.method("logout", http_method="POST")


def whoami(client: ApiClient) -> str:
    result = client.method("frappe.auth.get_logged_user")
    return result.get("message")
```

Create `core/site.py`:

```python
from __future__ import annotations

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.auth import whoami


def ping(client: ApiClient) -> dict:
    return client.method("ping")


def site_status(client: ApiClient) -> dict:
    ping_result = ping(client)
    user = whoami(client)
    return {"reachable": True, "ping": ping_result.get("message"), "user": user}


def versions(client: ApiClient) -> dict:
    return client.method("frappe.utils.change_log.get_versions")
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/core erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py
git commit -m "feat: add erpnext api client and site services"
```

## Task 5: DocType And Document Domain Services

**Files:**
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/doctype.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/document.py`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py`

- [ ] **Step 1: Add failing domain service tests**

Append to `test_core.py`:

```python
from cli_anything.erpnext.core.document import create_doc, delete_doc, get_doc, list_docs, update_doc
from cli_anything.erpnext.core.doctype import required_fields, schema


class RecordingClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get_resource(self, doctype, name=None, params=None):
        self.calls.append(("get_resource", doctype, name, params))
        return self.responses.pop(0)

    def post_resource(self, doctype, data):
        self.calls.append(("post_resource", doctype, data))
        return self.responses.pop(0)

    def method(self, dotted_path, args=None, http_method="GET"):
        self.calls.append(("method", dotted_path, args, http_method))
        return self.responses.pop(0)


def test_schema_extracts_first_doc():
    client = RecordingClient([{"docs": [{"name": "Customer", "fields": []}]}])

    result = schema(client, "Customer")

    assert result["name"] == "Customer"
    assert client.calls[0][1] == "frappe.desk.form.load.getdoctype"


def test_required_fields_filters_visible_required_fields():
    client = RecordingClient([{"docs": [{"name": "Customer", "fields": [
        {"fieldname": "customer_name", "fieldtype": "Data", "reqd": 1, "hidden": 0},
        {"fieldname": "naming_series", "fieldtype": "Select", "reqd": 1, "hidden": 1},
        {"fieldname": "column_break", "fieldtype": "Column Break", "reqd": 1, "hidden": 0},
    ]}]}])

    result = required_fields(client, "Customer")

    assert result == [{"fieldname": "customer_name", "fieldtype": "Data", "reqd": 1, "hidden": 0}]


def test_list_docs_uses_frappe_client_get_list():
    client = RecordingClient([[{"name": "CUST-1"}]])

    result = list_docs(client, "Customer", fields=["name"], filters={"disabled": 0}, limit=5)

    assert result == [{"name": "CUST-1"}]
    assert client.calls[0] == (
        "method",
        "frappe.client.get_list",
        {"doctype": "Customer", "fields": ["name"], "filters": {"disabled": 0}, "limit_page_length": 5},
        "GET",
    )


def test_create_get_update_delete_doc_call_frappe_client_methods():
    client = RecordingClient([
        {"message": {"name": "CUST-1"}},
        {"message": {"name": "CUST-1", "customer_name": "Acme"}},
        {"message": {"name": "CUST-1", "customer_name": "Acme 2"}},
        {"message": None},
    ])

    assert create_doc(client, "Customer", {"customer_name": "Acme"})["name"] == "CUST-1"
    assert get_doc(client, "Customer", "CUST-1")["customer_name"] == "Acme"
    assert update_doc(client, "Customer", "CUST-1", {"customer_name": "Acme 2"})["customer_name"] == "Acme 2"
    assert delete_doc(client, "Customer", "CUST-1") is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: FAIL because doctype/document modules are missing.

- [ ] **Step 3: Write doctype and document modules**

Create `core/doctype.py`:

```python
from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient


STRUCTURAL_FIELD_TYPES = {"Section Break", "Column Break", "Tab Break", "HTML", "Button"}


def list_doctypes(client: ApiClient, module: str | None = None, custom: bool | None = None, table: bool | None = None, single: bool | None = None) -> list[dict[str, Any]]:
    filters: dict[str, Any] = {}
    if module:
        filters["module"] = module
    if custom is not None:
        filters["custom"] = int(custom)
    if table is not None:
        filters["istable"] = int(table)
    if single is not None:
        filters["issingle"] = int(single)
    result = client.get_resource(
        "DocType",
        params={
            "fields": ["name", "module", "custom", "issingle", "istable"],
            "filters": filters,
            "limit_page_length": 500,
            "order_by": "name asc",
        },
    )
    return result.get("data", result)


def schema(client: ApiClient, doctype: str) -> dict[str, Any]:
    result = client.method("frappe.desk.form.load.getdoctype", {"doctype": doctype})
    docs = result.get("docs") or []
    if not docs:
        return {}
    return docs[0]


def fields(client: ApiClient, doctype: str) -> list[dict[str, Any]]:
    return schema(client, doctype).get("fields", [])


def required_fields(client: ApiClient, doctype: str) -> list[dict[str, Any]]:
    return [
        field
        for field in fields(client, doctype)
        if field.get("reqd") and not field.get("hidden") and field.get("fieldtype") not in STRUCTURAL_FIELD_TYPES
    ]
```

Create `core/document.py`:

```python
from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def list_docs(
    client: ApiClient,
    doctype: str,
    fields: list[str] | None = None,
    filters: dict[str, Any] | list[Any] | None = None,
    limit: int = 20,
    order_by: str | None = None,
) -> list[dict[str, Any]]:
    args: dict[str, Any] = {"doctype": doctype, "fields": fields or ["name"], "limit_page_length": limit}
    if filters is not None:
        args["filters"] = filters
    if order_by:
        args["order_by"] = order_by
    return _message(client.method("frappe.client.get_list", args))


def count_docs(client: ApiClient, doctype: str, filters: dict[str, Any] | list[Any] | None = None) -> int:
    return int(_message(client.method("frappe.client.get_count", {"doctype": doctype, "filters": filters})))


def get_doc(client: ApiClient, doctype: str, name: str) -> dict[str, Any]:
    return _message(client.method("frappe.client.get", {"doctype": doctype, "name": name}))


def create_doc(client: ApiClient, doctype: str, data: dict[str, Any]) -> dict[str, Any]:
    payload = dict(data)
    payload.setdefault("doctype", doctype)
    return _message(client.method("frappe.client.insert", {"doc": payload}, http_method="POST"))


def update_doc(client: ApiClient, doctype: str, name: str, data: dict[str, Any]) -> dict[str, Any]:
    existing = get_doc(client, doctype, name)
    existing.update(data)
    return _message(client.method("frappe.client.save", {"doc": existing}, http_method="POST"))


def set_value(client: ApiClient, doctype: str, name: str, field: str, value: Any) -> dict[str, Any]:
    return _message(client.method("frappe.client.set_value", {"doctype": doctype, "name": name, "fieldname": field, "value": value}, http_method="POST"))


def delete_doc(client: ApiClient, doctype: str, name: str) -> Any:
    return _message(client.method("frappe.client.delete", {"doctype": doctype, "name": name}, http_method="POST"))


def rename_doc(client: ApiClient, doctype: str, old_name: str, new_name: str, merge: bool = False) -> str:
    return _message(client.method("frappe.client.rename_doc", {"doctype": doctype, "old_name": old_name, "new_name": new_name, "merge": merge}, http_method="POST"))


def submit_doc(client: ApiClient, doctype: str, name: str) -> dict[str, Any]:
    return _message(client.method("frappe.client.submit", {"doc": get_doc(client, doctype, name)}, http_method="POST"))


def cancel_doc(client: ApiClient, doctype: str, name: str) -> dict[str, Any]:
    return _message(client.method("frappe.client.cancel", {"doctype": doctype, "name": name}, http_method="POST"))
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/core/doctype.py erpnext/agent-harness/cli_anything/erpnext/core/document.py erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py
git commit -m "feat: add erpnext doctype and document services"
```

## Task 6: Click Wiring For Auth, Site, DocType, And Document Commands

**Files:**
- Modify: `erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/tests/test_cli.py`

- [ ] **Step 1: Write failing Click tests**

Create `test_cli.py`:

```python
import json

from click.testing import CliRunner

from cli_anything.erpnext import erpnext_cli
from cli_anything.erpnext.core.config import CliConfig, ConfigStore, Profile


def parse_json(result):
    return json.loads(result.stdout)


def test_site_status_json_uses_service(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    store = ConfigStore()
    store.save(CliConfig(profiles={"local": Profile(name="local", url="http://localhost:8090")}))
    monkeypatch.setattr(erpnext_cli.site_core, "site_status", lambda client: {"reachable": True, "user": "Administrator"})

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "site", "status"])

    assert result.exit_code == 0
    data = parse_json(result)
    assert data["ok"] is True
    assert data["command"] == "site.status"
    assert data["data"]["user"] == "Administrator"


def test_doctype_required_json(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    ConfigStore().save(CliConfig(profiles={"local": Profile(name="local", url="http://localhost:8090")}))
    monkeypatch.setattr(erpnext_cli.doctype_core, "required_fields", lambda client, doctype: [{"fieldname": "customer_name"}])

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "doctype", "required", "Customer"])

    assert result.exit_code == 0
    assert parse_json(result)["data"] == [{"fieldname": "customer_name"}]


def test_doc_create_parses_json(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    ConfigStore().save(CliConfig(profiles={"local": Profile(name="local", url="http://localhost:8090")}))
    monkeypatch.setattr(erpnext_cli.document_core, "create_doc", lambda client, doctype, data: {"name": "CUST-1", **data})

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "doc", "create", "Customer", "--data", '{"customer_name":"Acme"}'])

    assert result.exit_code == 0
    data = parse_json(result)
    assert data["data"]["name"] == "CUST-1"
    assert data["meta"]["doctype"] == "Customer"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_cli.py -v
```

Expected: FAIL because command implementations are not wired.

- [ ] **Step 3: Replace CLI skeleton with shared context and commands**

Modify `erpnext_cli.py` to include:

```python
from __future__ import annotations

import json
import sys
from typing import Any

import click

from cli_anything.erpnext import __version__
from cli_anything.erpnext.core import document as document_core
from cli_anything.erpnext.core import doctype as doctype_core
from cli_anything.erpnext.core import site as site_core
from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.config import ConfigStore, Profile, redact_profile
from cli_anything.erpnext.core.errors import FrappeError
from cli_anything.erpnext.core.input import load_json_arg
from cli_anything.erpnext.core.output import error_envelope, success_envelope


def _echo(ctx: click.Context, payload: dict[str, Any]) -> None:
    if ctx.obj.get("use_json"):
        click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
    elif payload.get("ok"):
        click.echo(json.dumps(payload["data"], ensure_ascii=False, indent=2))
    else:
        click.echo(payload["error"]["message"], err=True)


def _store() -> ConfigStore:
    return ConfigStore()


def _profile(ctx: click.Context) -> Profile:
    config = _store().load()
    name = ctx.obj.get("profile") or config.active_profile
    profile = config.profiles[name]
    if ctx.obj.get("url"):
        profile = Profile(name=profile.name, url=ctx.obj["url"], auth_type=profile.auth_type, user=profile.user, cookies=profile.cookies, api_key=profile.api_key, api_secret=profile.api_secret)
    return profile


def _client(ctx: click.Context) -> ApiClient:
    profile = _profile(ctx)
    return ApiClient(profile.url, profile=profile)


def _run(ctx: click.Context, command: str, fn, meta: dict[str, Any] | None = None) -> None:
    profile = _profile(ctx)
    try:
        data = fn(_client(ctx))
        _echo(ctx, success_envelope(command, data, profile=profile.name, url=profile.url, meta=meta))
    except FrappeError as exc:
        _echo(ctx, error_envelope(command, exc, profile=profile.name, url=profile.url))
        raise click.exceptions.Exit(1)
    except Exception as exc:
        err = FrappeError(str(exc), error_type=exc.__class__.__name__)
        _echo(ctx, error_envelope(command, err, profile=profile.name, url=profile.url))
        raise click.exceptions.Exit(1)


@click.group(invoke_without_command=True, help="cli-anything-erpnext: agent CLI for ERPNext")
@click.option("--json", "use_json", is_flag=True, help="Output machine-readable JSON.")
@click.option("--profile", default=None, help="Profile name.")
@click.option("--url", default=None, help="Override profile URL for this command.")
@click.option("--verbose", is_flag=True, help="Include verbose diagnostics.")
@click.option("--dry-run", is_flag=True, help="Avoid local config/session writes where possible.")
@click.pass_context
def cli(ctx: click.Context, use_json: bool, profile: str | None, url: str | None, verbose: bool, dry_run: bool) -> None:
    ctx.ensure_object(dict)
    ctx.obj.update({"use_json": use_json, "profile": profile, "url": url, "verbose": verbose, "dry_run": dry_run})
    if ctx.invoked_subcommand is None:
        ctx.invoke(repl)
```

Keep the command group declarations from Task 1, then add these commands:

```python
@site.command("status")
@click.pass_context
def site_status_command(ctx: click.Context) -> None:
    _run(ctx, "site.status", site_core.site_status)


@doctype.command("list")
@click.option("--module", "module_name", default=None)
@click.option("--custom", is_flag=True, default=False)
@click.option("--table", is_flag=True, default=False)
@click.option("--single", is_flag=True, default=False)
@click.pass_context
def doctype_list_command(ctx: click.Context, module_name: str | None, custom: bool, table: bool, single: bool) -> None:
    _run(ctx, "doctype.list", lambda client: doctype_core.list_doctypes(client, module=module_name, custom=True if custom else None, table=True if table else None, single=True if single else None))


@doctype.command("schema")
@click.argument("doctype_name")
@click.pass_context
def doctype_schema_command(ctx: click.Context, doctype_name: str) -> None:
    _run(ctx, "doctype.schema", lambda client: doctype_core.schema(client, doctype_name), {"doctype": doctype_name})


@doctype.command("required")
@click.argument("doctype_name")
@click.pass_context
def doctype_required_command(ctx: click.Context, doctype_name: str) -> None:
    _run(ctx, "doctype.required", lambda client: doctype_core.required_fields(client, doctype_name), {"doctype": doctype_name})


@doc.command("list")
@click.argument("doctype_name")
@click.option("--fields", default=None)
@click.option("--filters", default=None)
@click.option("--limit", default=20, type=int)
@click.option("--order-by", default=None)
@click.pass_context
def doc_list_command(ctx: click.Context, doctype_name: str, fields: str | None, filters: str | None, limit: int, order_by: str | None) -> None:
    _run(ctx, "doc.list", lambda client: document_core.list_docs(client, doctype_name, fields=load_json_arg(fields) if fields else ["name"], filters=load_json_arg(filters) if filters else None, limit=limit, order_by=order_by), {"doctype": doctype_name})


@doc.command("get")
@click.argument("doctype_name")
@click.argument("name")
@click.pass_context
def doc_get_command(ctx: click.Context, doctype_name: str, name: str) -> None:
    _run(ctx, "doc.get", lambda client: document_core.get_doc(client, doctype_name, name), {"doctype": doctype_name, "name": name})


@doc.command("create")
@click.argument("doctype_name")
@click.option("--data", required=True)
@click.pass_context
def doc_create_command(ctx: click.Context, doctype_name: str, data: str) -> None:
    _run(ctx, "doc.create", lambda client: document_core.create_doc(client, doctype_name, load_json_arg(data)), {"doctype": doctype_name})
```

Add these document commands in the same file:

```python
@doc.command("count")
@click.argument("doctype_name")
@click.option("--filters", default=None)
@click.pass_context
def doc_count_command(ctx: click.Context, doctype_name: str, filters: str | None) -> None:
    _run(ctx, "doc.count", lambda client: document_core.count_docs(client, doctype_name, load_json_arg(filters) if filters else None), {"doctype": doctype_name})


@doc.command("update")
@click.argument("doctype_name")
@click.argument("name")
@click.option("--data", required=True)
@click.pass_context
def doc_update_command(ctx: click.Context, doctype_name: str, name: str, data: str) -> None:
    _run(ctx, "doc.update", lambda client: document_core.update_doc(client, doctype_name, name, load_json_arg(data)), {"doctype": doctype_name, "name": name})


@doc.command("set")
@click.argument("doctype_name")
@click.argument("name")
@click.argument("field")
@click.argument("value")
@click.pass_context
def doc_set_command(ctx: click.Context, doctype_name: str, name: str, field: str, value: str) -> None:
    parsed_value = load_json_arg(value) if value[:1] in "[{\"" else value
    _run(ctx, "doc.set", lambda client: document_core.set_value(client, doctype_name, name, field, parsed_value), {"doctype": doctype_name, "name": name, "field": field})


@doc.command("delete")
@click.argument("doctype_name")
@click.argument("name")
@click.option("--yes", is_flag=True, help="Confirm deletion.")
@click.pass_context
def doc_delete_command(ctx: click.Context, doctype_name: str, name: str, yes: bool) -> None:
    if not yes:
        raise click.ClickException("Deletion requires --yes.")
    _run(ctx, "doc.delete", lambda client: document_core.delete_doc(client, doctype_name, name), {"doctype": doctype_name, "name": name})


@doc.command("rename")
@click.argument("doctype_name")
@click.argument("old_name")
@click.argument("new_name")
@click.option("--merge", is_flag=True)
@click.pass_context
def doc_rename_command(ctx: click.Context, doctype_name: str, old_name: str, new_name: str, merge: bool) -> None:
    _run(ctx, "doc.rename", lambda client: document_core.rename_doc(client, doctype_name, old_name, new_name, merge), {"doctype": doctype_name, "old_name": old_name, "new_name": new_name})


@doc.command("submit")
@click.argument("doctype_name")
@click.argument("name")
@click.pass_context
def doc_submit_command(ctx: click.Context, doctype_name: str, name: str) -> None:
    _run(ctx, "doc.submit", lambda client: document_core.submit_doc(client, doctype_name, name), {"doctype": doctype_name, "name": name})


@doc.command("cancel")
@click.argument("doctype_name")
@click.argument("name")
@click.pass_context
def doc_cancel_command(ctx: click.Context, doctype_name: str, name: str) -> None:
    _run(ctx, "doc.cancel", lambda client: document_core.cancel_doc(client, doctype_name, name), {"doctype": doctype_name, "name": name})
```

- [ ] **Step 4: Run CLI tests**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_cli.py -v
python -m pytest cli_anything/erpnext/tests/test_full_e2e.py::TestCLISubprocess::test_help_displays_command_groups -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py erpnext/agent-harness/cli_anything/erpnext/tests/test_cli.py
git commit -m "feat: wire erpnext core cli commands"
```

## Task 7: Remaining Domain Modules And Commands

**Files:**
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/methods.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/reports.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/files.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/printing.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/workflow.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/core/fixtures.py`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/test_core.py`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/test_cli.py`

- [ ] **Step 1: Add failing service tests for remaining domains**

Append to `test_core.py`:

```python
from cli_anything.erpnext.core.files import list_attachments
from cli_anything.erpnext.core.fixtures import export_fixture
from cli_anything.erpnext.core.methods import call_method
from cli_anything.erpnext.core.printing import print_html
from cli_anything.erpnext.core.reports import run_report
from cli_anything.erpnext.core.workflow import apply_workflow


def test_call_method_delegates_to_client():
    client = RecordingClient([{"message": {"ok": True}}])

    assert call_method(client, "frappe.ping", {"x": 1}, "POST") == {"ok": True}


def test_run_report_uses_query_report_endpoint():
    client = RecordingClient([{"message": {"result": [{"customer": "Acme"}]}}])

    result = run_report(client, "Customer Ledger", {"company": "Demo"})

    assert result["result"] == [{"customer": "Acme"}]
    assert client.calls[0][1] == "frappe.desk.query_report.run"


def test_list_attachments_filters_file_doctype():
    client = RecordingClient([[{"name": "FILE-1"}]])

    result = list_attachments(client, "Customer", "CUST-1")

    assert result == [{"name": "FILE-1"}]


def test_print_html_calls_printview_endpoint():
    client = RecordingClient([{"message": "<html>Invoice</html>"}])

    result = print_html(client, "Sales Invoice", "SINV-1", "Standard")

    assert "Invoice" in result


def test_apply_workflow_calls_workflow_method():
    client = RecordingClient([{"message": {"name": "DOC-1", "workflow_state": "Approved"}}])

    result = apply_workflow(client, "Expense Claim", "DOC-1", "Approve")

    assert result["workflow_state"] == "Approved"


def test_export_fixture_uses_document_list():
    client = RecordingClient([[{"name": "CUST-1"}], {"message": {"name": "CUST-1", "doctype": "Customer"}}])

    result = export_fixture(client, "Customer", filters=None)

    assert result == [{"name": "CUST-1", "doctype": "Customer"}]
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py -v
```

Expected: FAIL because remaining domain modules are missing.

- [ ] **Step 3: Write remaining domain modules**

Each module should wrap one API surface:

`core/methods.py`:

```python
from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient


def _message(result: Any) -> Any:
    return result.get("message") if isinstance(result, dict) and "message" in result else result


def call_method(client: ApiClient, dotted_path: str, args: dict[str, Any] | None = None, http_method: str = "GET") -> Any:
    return _message(client.method(dotted_path, args or {}, http_method=http_method.upper()))


def describe_method(dotted_path: str) -> dict[str, Any]:
    return {"method": dotted_path, "introspection": "best-effort", "call_command": f"method call {dotted_path} --args '{{}}' --json"}
```

`core/reports.py`:

```python
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import list_docs


def _message(result: Any) -> Any:
    return result.get("message") if isinstance(result, dict) and "message" in result else result


def list_reports(client: ApiClient, ref_doctype: str | None = None) -> list[dict[str, Any]]:
    filters = {"ref_doctype": ref_doctype} if ref_doctype else None
    return list_docs(client, "Report", fields=["name", "report_type", "ref_doctype", "disabled"], filters=filters, limit=200, order_by="name asc")


def run_report(client: ApiClient, report_name: str, filters: dict[str, Any] | None = None) -> dict[str, Any]:
    return _message(client.method("frappe.desk.query_report.run", {"report_name": report_name, "filters": filters or {}}, http_method="GET"))


def export_report_csv(data: dict[str, Any], path: str | Path) -> str:
    rows = data.get("result") or []
    columns = data.get("columns") or []
    fieldnames = [col.get("fieldname") for col in columns if col.get("fieldname")] or sorted({key for row in rows for key in row.keys()})
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return str(output)
```

`core/files.py`:

```python
from __future__ import annotations

from pathlib import Path
from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import delete_doc, list_docs


def list_attachments(client: ApiClient, doctype: str, docname: str) -> list[dict[str, Any]]:
    return list_docs(client, "File", fields=["name", "file_name", "file_url", "is_private"], filters={"attached_to_doctype": doctype, "attached_to_name": docname}, limit=200)


def upload_file(client: ApiClient, path: str | Path, doctype: str | None = None, docname: str | None = None, is_private: bool = False) -> Any:
    p = Path(path)
    with p.open("rb") as handle:
        files = {"file": (p.name, handle)}
        data = {"doctype": doctype or "", "docname": docname or "", "is_private": int(is_private)}
        return client.request("POST", "/api/method/upload_file", command="file.upload", data=data, files=files).get("message")


def delete_file(client: ApiClient, file_name: str) -> Any:
    return delete_doc(client, "File", file_name)
```

`core/printing.py`:

```python
from __future__ import annotations

from pathlib import Path
from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import list_docs


def print_formats(client: ApiClient, doctype: str) -> list[dict[str, Any]]:
    return list_docs(client, "Print Format", fields=["name", "doc_type", "standard"], filters={"doc_type": doctype}, limit=200)


def print_html(client: ApiClient, doctype: str, name: str, print_format: str | None = None) -> str:
    result = client.method("frappe.www.printview.get_html_and_style", {"doctype": doctype, "name": name, "format": print_format or "Standard"})
    return result.get("message") if isinstance(result, dict) and "message" in result else str(result)


def write_output(path: str | Path, content: str | bytes) -> str:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        output.write_bytes(content)
    else:
        output.write_text(content, encoding="utf-8")
    return str(output)
```

`core/workflow.py`:

```python
from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import get_doc


def workflow_actions(client: ApiClient, doctype: str, name: str) -> Any:
    doc = get_doc(client, doctype, name)
    return client.method("frappe.model.workflow.get_transitions", {"doc": doc})


def apply_workflow(client: ApiClient, doctype: str, name: str, action: str) -> Any:
    doc = get_doc(client, doctype, name)
    result = client.method("frappe.model.workflow.apply_workflow", {"doc": doc, "action": action}, http_method="POST")
    return result.get("message") if isinstance(result, dict) and "message" in result else result
```

`core/fixtures.py`:

```python
from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import create_doc, get_doc, list_docs, submit_doc


def export_fixture(client: ApiClient, doctype: str, filters: dict[str, Any] | list[Any] | None = None) -> list[dict[str, Any]]:
    rows = list_docs(client, doctype, fields=["name"], filters=filters, limit=500)
    return [get_doc(client, doctype, row["name"]) for row in rows]


def import_fixture(client: ApiClient, docs: list[dict[str, Any]], submit: bool = False) -> list[dict[str, Any]]:
    created = []
    for doc in docs:
        doctype = doc["doctype"]
        new_doc = create_doc(client, doctype, doc)
        if submit:
            new_doc = submit_doc(client, doctype, new_doc["name"])
        created.append(new_doc)
    return created
```

- [ ] **Step 4: Add CLI commands for method, report, file, print, workflow, and fixture**

Modify `erpnext_cli.py` to import the new modules:

```python
from pathlib import Path

from cli_anything.erpnext.core import files as files_core
from cli_anything.erpnext.core import fixtures as fixtures_core
from cli_anything.erpnext.core import methods as methods_core
from cli_anything.erpnext.core import printing as printing_core
from cli_anything.erpnext.core import reports as reports_core
from cli_anything.erpnext.core import workflow as workflow_core
```

Add these command functions:

```python
@method.command("call")
@click.argument("dotted_path")
@click.option("--args", "args_json", default="{}")
@click.option("--method", "http_method", default="GET", type=click.Choice(["GET", "POST"], case_sensitive=False))
@click.pass_context
def method_call_command(ctx: click.Context, dotted_path: str, args_json: str, http_method: str) -> None:
    _run(ctx, "method.call", lambda client: methods_core.call_method(client, dotted_path, load_json_arg(args_json) or {}, http_method), {"method": dotted_path})


@method.command("describe")
@click.argument("dotted_path")
@click.pass_context
def method_describe_command(ctx: click.Context, dotted_path: str) -> None:
    profile = _profile(ctx)
    data = methods_core.describe_method(dotted_path)
    _echo(ctx, success_envelope("method.describe", data, profile=profile.name, url=profile.url, meta={"method": dotted_path}))


@report.command("list")
@click.option("--doctype", "ref_doctype", default=None)
@click.pass_context
def report_list_command(ctx: click.Context, ref_doctype: str | None) -> None:
    _run(ctx, "report.list", lambda client: reports_core.list_reports(client, ref_doctype), {"doctype": ref_doctype})


@report.command("run")
@click.argument("report_name")
@click.option("--filters", default="{}")
@click.pass_context
def report_run_command(ctx: click.Context, report_name: str, filters: str) -> None:
    _run(ctx, "report.run", lambda client: reports_core.run_report(client, report_name, load_json_arg(filters) or {}), {"report": report_name})


@report.command("export")
@click.argument("report_name")
@click.option("--format", "output_format", default="json", type=click.Choice(["json", "csv"]))
@click.option("--filters", default="{}")
@click.option("--out", "out_path", required=True)
@click.pass_context
def report_export_command(ctx: click.Context, report_name: str, output_format: str, filters: str, out_path: str) -> None:
    def action(client):
        data = reports_core.run_report(client, report_name, load_json_arg(filters) or {})
        output = Path(out_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        if output_format == "json":
            output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            reports_core.export_report_csv(data, output)
        return {"path": str(output.resolve()), "format": output_format}

    _run(ctx, "report.export", action, {"report": report_name, "format": output_format})


@file_group.command("upload")
@click.argument("path")
@click.option("--doctype", "doctype_name", default=None)
@click.option("--docname", default=None)
@click.option("--private", "is_private", is_flag=True)
@click.pass_context
def file_upload_command(ctx: click.Context, path: str, doctype_name: str | None, docname: str | None, is_private: bool) -> None:
    _run(ctx, "file.upload", lambda client: files_core.upload_file(client, path, doctype_name, docname, is_private), {"path": path, "doctype": doctype_name, "name": docname})


@file_group.command("list")
@click.argument("doctype_name")
@click.argument("docname")
@click.pass_context
def file_list_command(ctx: click.Context, doctype_name: str, docname: str) -> None:
    _run(ctx, "file.list", lambda client: files_core.list_attachments(client, doctype_name, docname), {"doctype": doctype_name, "name": docname})


@file_group.command("delete")
@click.argument("file_name")
@click.option("--yes", is_flag=True)
@click.pass_context
def file_delete_command(ctx: click.Context, file_name: str, yes: bool) -> None:
    if not yes:
        raise click.ClickException("Deletion requires --yes.")
    _run(ctx, "file.delete", lambda client: files_core.delete_file(client, file_name), {"file": file_name})


@print_group.command("formats")
@click.argument("doctype_name")
@click.pass_context
def print_formats_command(ctx: click.Context, doctype_name: str) -> None:
    _run(ctx, "print.formats", lambda client: printing_core.print_formats(client, doctype_name), {"doctype": doctype_name})


@print_group.command("html")
@click.argument("doctype_name")
@click.argument("name")
@click.option("--format", "print_format", default=None)
@click.option("--out", "out_path", default=None)
@click.pass_context
def print_html_command(ctx: click.Context, doctype_name: str, name: str, print_format: str | None, out_path: str | None) -> None:
    def action(client):
        html = printing_core.print_html(client, doctype_name, name, print_format)
        if out_path:
            return {"path": printing_core.write_output(out_path, html)}
        return {"html": html}

    _run(ctx, "print.html", action, {"doctype": doctype_name, "name": name})


@workflow.command("actions")
@click.argument("doctype_name")
@click.argument("name")
@click.pass_context
def workflow_actions_command(ctx: click.Context, doctype_name: str, name: str) -> None:
    _run(ctx, "workflow.actions", lambda client: workflow_core.workflow_actions(client, doctype_name, name), {"doctype": doctype_name, "name": name})


@workflow.command("apply")
@click.argument("doctype_name")
@click.argument("name")
@click.argument("action")
@click.pass_context
def workflow_apply_command(ctx: click.Context, doctype_name: str, name: str, action: str) -> None:
    _run(ctx, "workflow.apply", lambda client: workflow_core.apply_workflow(client, doctype_name, name, action), {"doctype": doctype_name, "name": name, "action": action})


@fixture.command("export")
@click.argument("doctype_name")
@click.option("--filters", default=None)
@click.option("--out", "out_path", required=True)
@click.pass_context
def fixture_export_command(ctx: click.Context, doctype_name: str, filters: str | None, out_path: str) -> None:
    def action(client):
        docs = fixtures_core.export_fixture(client, doctype_name, load_json_arg(filters) if filters else None)
        output = Path(out_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(docs, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"path": str(output.resolve()), "count": len(docs)}

    _run(ctx, "fixture.export", action, {"doctype": doctype_name})


@fixture.command("import")
@click.argument("path")
@click.option("--submit", is_flag=True)
@click.pass_context
def fixture_import_command(ctx: click.Context, path: str, submit: bool) -> None:
    docs = load_json_arg(path)
    _run(ctx, "fixture.import", lambda client: fixtures_core.import_fixture(client, docs, submit), {"path": path, "submit": submit})
```

- [ ] **Step 5: Add Click tests for one representative command in each group**

Append to `test_cli.py`:

```python
def test_method_call_json(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    ConfigStore().save(CliConfig(profiles={"local": Profile(name="local", url="http://localhost:8090")}))
    monkeypatch.setattr(erpnext_cli.methods_core, "call_method", lambda client, dotted_path, args, http_method: {"method": dotted_path, "args": args})

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "method", "call", "frappe.ping", "--args", '{"x":1}', "--method", "POST"])

    assert result.exit_code == 0
    assert parse_json(result)["data"] == {"method": "frappe.ping", "args": {"x": 1}}


def test_report_run_json(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    ConfigStore().save(CliConfig(profiles={"local": Profile(name="local", url="http://localhost:8090")}))
    monkeypatch.setattr(erpnext_cli.reports_core, "run_report", lambda client, report_name, filters: {"result": []})

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "report", "run", "Customer Ledger", "--filters", "{}"])

    assert result.exit_code == 0
    assert parse_json(result)["data"] == {"result": []}
```

- [ ] **Step 6: Run tests**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_core.py cli_anything/erpnext/tests/test_cli.py -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/core erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py erpnext/agent-harness/cli_anything/erpnext/tests
git commit -m "feat: add erpnext extended domain commands"
```

## Task 8: REPL, Skill Files, And Documentation

**Files:**
- Modify: `erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py`
- Copy: `C:\Users\bestarc\.agents\skills\cli-anything\repl_skin.py` to `erpnext/agent-harness/cli_anything/erpnext/utils/repl_skin.py`
- Create: `erpnext/agent-harness/cli_anything/erpnext/utils/__init__.py`
- Create: `skills/cli-anything-erpnext/SKILL.md`
- Create: `erpnext/agent-harness/cli_anything/erpnext/skills/SKILL.md`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/README.md`
- Modify: `erpnext/agent-harness/ERPNEXT.md`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/test_cli.py`

- [ ] **Step 1: Add failing REPL and skill tests**

Append to `test_cli.py`:

```python
from pathlib import Path


def test_default_command_enters_repl_and_exits(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    result = CliRunner().invoke(erpnext_cli.cli, [], input="exit\n")

    assert result.exit_code == 0
    assert "cli-anything-erpnext" in result.stdout


def test_packaged_skill_exists():
    root = Path(__file__).resolve().parents[5]
    canonical = root / "skills" / "cli-anything-erpnext" / "SKILL.md"
    packaged = Path(__file__).resolve().parents[1] / "skills" / "SKILL.md"

    assert canonical.exists()
    assert packaged.exists()
    assert "name: cli-anything-erpnext" in canonical.read_text(encoding="utf-8")
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_cli.py -v
```

Expected: FAIL because REPL behavior and skill files are incomplete.

- [ ] **Step 3: Copy ReplSkin and add minimal REPL loop**

Run:

```powershell
New-Item -ItemType Directory -Force erpnext/agent-harness/cli_anything/erpnext/utils | Out-Null
Copy-Item C:\Users\bestarc\.agents\skills\cli-anything\repl_skin.py erpnext/agent-harness/cli_anything/erpnext/utils/repl_skin.py
```

Create `utils/__init__.py`:

```python
"""Utility helpers for cli-anything-erpnext."""
```

Modify the `repl` command:

```python
@cli.command()
def repl() -> None:
    """Start the ERPNext REPL."""
    from cli_anything.erpnext.utils.repl_skin import ReplSkin

    skin = ReplSkin("erpnext", version=__version__)
    skin.print_banner()
    while True:
        try:
            line = click.prompt("erpnext", default="", show_default=False)
        except (EOFError, KeyboardInterrupt):
            click.echo()
            break
        if line.strip().lower() in {"exit", "quit", ":q"}:
            break
        if line.strip():
            click.echo("Run one-shot commands from your shell, for example: cli-anything-erpnext --json site status")
    skin.print_goodbye()
```

- [ ] **Step 4: Create canonical and packaged skill files**

Create both skill files with identical content:

```markdown
---
name: cli-anything-erpnext
description: Use when controlling ERPNext or Frappe through the cli-anything ERPNext CLI, including DocType CRUD, metadata introspection, reports, files, print output, workflows, fixtures, and whitelisted method calls.
---

# cli-anything-erpnext

Use `cli-anything-erpnext` to control ERPNext through real Frappe APIs.

Always prefer `--json` for agent workflows.

## Local ERPNext

Default local site:

- URL: `http://localhost:8090`
- User: `Administrator`

Login:

```powershell
cli-anything-erpnext auth login --url http://localhost:8090 --user Administrator --password admin --profile local --json
```

## Agent Flow

1. `cli-anything-erpnext --json site status`
2. `cli-anything-erpnext --json auth whoami`
3. `cli-anything-erpnext --json doctype schema Customer`
4. `cli-anything-erpnext --json doctype required Customer`
5. `cli-anything-erpnext --json doc create Customer --data "{\"customer_name\":\"Acme\",\"customer_type\":\"Company\"}"`
6. `cli-anything-erpnext --json doc get Customer CUST-0001`

## Command Groups

- `auth`: login, token auth, profiles, whoami, logout.
- `site`: status and version checks.
- `doctype`: list schemas, fields, required fields, permissions.
- `doc`: list, count, get, create, update, set, delete, rename, submit, cancel.
- `method`: call whitelisted Frappe methods.
- `report`: list, run, and export reports.
- `file`: upload, attach, list, download, delete files.
- `print`: render HTML or PDF print outputs.
- `workflow`: list and apply workflow actions.
- `fixture`: import and export JSON documents.

## Rules For Agents

- Inspect DocType schema before creating or updating documents.
- Use `method call` only for whitelisted methods.
- Treat ERPNext mutations as committed server-side operations.
- Read structured errors and follow their `suggestion` field.
```

- [ ] **Step 5: Expand README with practical commands**

Replace `erpnext/agent-harness/cli_anything/erpnext/README.md` with:

```markdown
# cli-anything-erpnext

Agent-oriented CLI harness for ERPNext and Frappe.

## Install

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
pip install -e .
```

## Local Login

```powershell
cli-anything-erpnext --json auth login --url http://localhost:8090 --user Administrator --password admin --profile local
cli-anything-erpnext --json auth whoami
cli-anything-erpnext --json site status
```

## Remote Token Profile

```powershell
cli-anything-erpnext --json auth token --url https://erp.example.com --api-key KEY --api-secret SECRET --profile remote
cli-anything-erpnext --json auth use remote
```

## DocType Discovery

```powershell
cli-anything-erpnext --json doctype list --module Selling
cli-anything-erpnext --json doctype schema Customer
cli-anything-erpnext --json doctype required Customer
```

## Document CRUD

```powershell
cli-anything-erpnext --json doc list Customer --fields "[\"name\",\"customer_name\"]" --limit 5
cli-anything-erpnext --json doc create Customer --data "{\"customer_name\":\"Acme\",\"customer_type\":\"Company\"}"
cli-anything-erpnext --json doc get Customer CUST-0001
cli-anything-erpnext --json doc update Customer CUST-0001 --data "{\"customer_name\":\"Acme Updated\"}"
cli-anything-erpnext --json doc delete Customer CUST-0001 --yes
```

## Method Calls

```powershell
cli-anything-erpnext --json method call frappe.auth.get_logged_user
cli-anything-erpnext --json method call frappe.client.get_count --args "{\"doctype\":\"Customer\"}"
```

## Reports

```powershell
cli-anything-erpnext --json report list --doctype Customer
cli-anything-erpnext --json report run "Customer Ledger" --filters "{}"
cli-anything-erpnext --json report export "Customer Ledger" --format csv --filters "{}" --out .\customer-ledger.csv
```

## Files

```powershell
cli-anything-erpnext --json file upload .\note.txt --doctype Customer --docname CUST-0001
cli-anything-erpnext --json file list Customer CUST-0001
```

## Tests

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -m pytest cli_anything/erpnext/tests -v
$env:CLI_ANYTHING_FORCE_INSTALLED='1'; python -m pytest cli_anything/erpnext/tests -v -s; Remove-Item Env:\CLI_ANYTHING_FORCE_INSTALLED
```
```

- [ ] **Step 6: Run tests**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_cli.py -v
python -m pytest cli_anything/erpnext/tests/test_full_e2e.py::TestCLISubprocess::test_help_displays_command_groups -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/utils erpnext/agent-harness/cli_anything/erpnext/skills skills/cli-anything-erpnext erpnext/agent-harness/cli_anything/erpnext/README.md erpnext/agent-harness/ERPNEXT.md erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py erpnext/agent-harness/cli_anything/erpnext/tests/test_cli.py
git commit -m "feat: add erpnext repl and agent skill"
```

## Task 9: Real ERPNext E2E Coverage

**Files:**
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/test_full_e2e.py`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md`

- [ ] **Step 1: Add failing real ERPNext tests**

Append to `test_full_e2e.py`:

```python
import json
import time
import uuid


def _json_out(result: subprocess.CompletedProcess[str]) -> dict:
    return json.loads(result.stdout)


class TestLocalERPNextE2E:
    CLI_BASE = _resolve_cli("cli-anything-erpnext")

    def run_cli(self, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(self.CLI_BASE + args, capture_output=True, text=True, check=check)

    def test_local_site_status_and_customer_crud(self):
        home = os.environ.copy()
        unique = f"CLI Test {uuid.uuid4().hex[:10]}"

        login = self.run_cli([
            "--json",
            "auth",
            "login",
            "--url",
            os.environ.get("ERPNEXT_CLI_E2E_URL", "http://localhost:8090"),
            "--user",
            os.environ.get("ERPNEXT_CLI_E2E_USER", "Administrator"),
            "--password",
            os.environ.get("ERPNEXT_CLI_E2E_PASSWORD", "admin"),
            "--profile",
            "local",
        ])
        assert _json_out(login)["ok"] is True

        status = self.run_cli(["--json", "site", "status"])
        assert _json_out(status)["ok"] is True

        schema = self.run_cli(["--json", "doctype", "schema", "Customer"])
        assert _json_out(schema)["data"]["name"] == "Customer"

        create = self.run_cli([
            "--json",
            "doc",
            "create",
            "Customer",
            "--data",
            json.dumps({"customer_name": unique, "customer_type": "Company"}),
        ])
        created = _json_out(create)["data"]
        name = created["name"]

        try:
            fetched = _json_out(self.run_cli(["--json", "doc", "get", "Customer", name]))["data"]
            assert fetched["customer_name"] == unique

            updated = _json_out(self.run_cli([
                "--json",
                "doc",
                "update",
                "Customer",
                name,
                "--data",
                json.dumps({"customer_name": unique + " Updated"}),
            ]))["data"]
            assert updated["customer_name"].endswith("Updated")
        finally:
            self.run_cli(["--json", "doc", "delete", "Customer", name, "--yes"], check=False)
```

- [ ] **Step 2: Run the test to verify it fails where commands are incomplete**

Run:

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -m pytest cli_anything/erpnext/tests/test_full_e2e.py::TestLocalERPNextE2E::test_local_site_status_and_customer_crud -v -s
```

Expected: FAIL if auth commands, update, delete, or live API details are incomplete. If it fails due to ERPNext being down, start it with `docker compose -p erpnext_cli -f C:\Users\bestarc\Desktop\erpnext-cli\compose.yaml up -d` and rerun.

- [ ] **Step 3: Complete auth/update/delete command behavior to satisfy E2E**

Ensure these commands exist and use tested services:

- `auth login --url URL --user USER --password PASSWORD --profile PROFILE`
- `auth whoami`
- `auth profiles`
- `auth use PROFILE`
- `auth token`
- `doc update DOCTYPE NAME --data JSON`
- `doc delete DOCTYPE NAME --yes`

`auth login` must save the updated profile unless `--dry-run` is set. `doc delete` must require `--yes`.

- [ ] **Step 4: Run E2E again**

Run:

```powershell
python -m pytest cli_anything/erpnext/tests/test_full_e2e.py::TestLocalERPNextE2E::test_local_site_status_and_customer_crud -v -s
```

Expected: PASS.

- [ ] **Step 5: Commit**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/erpnext_cli.py erpnext/agent-harness/cli_anything/erpnext/tests/test_full_e2e.py erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md
git commit -m "test: add erpnext live customer e2e"
```

## Task 10: Final Verification And TEST.md Results

**Files:**
- Modify: `erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/README.md`
- Modify: `skills/cli-anything-erpnext/SKILL.md`
- Modify: `erpnext/agent-harness/cli_anything/erpnext/skills/SKILL.md`

- [ ] **Step 1: Run the full unit and CLI suite**

Run:

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -m pytest cli_anything/erpnext/tests -v
```

Expected: PASS.

- [ ] **Step 2: Run installed-command verification**

Run:

```powershell
$env:CLI_ANYTHING_FORCE_INSTALLED='1'
python -m pytest cli_anything/erpnext/tests -v -s
Remove-Item Env:\CLI_ANYTHING_FORCE_INSTALLED
```

Expected: PASS and output includes `[_resolve_cli] Using installed command:`.

- [ ] **Step 3: Run manual smoke commands**

Run:

```powershell
cli-anything-erpnext --help
cli-anything-erpnext --json site status
cli-anything-erpnext --json doctype required Customer
cli-anything-erpnext --json doc list Customer --fields "[\"name\",\"customer_name\"]" --limit 3
```

Expected: each command exits 0 and JSON commands return `ok: true`.

- [ ] **Step 4: Append results to TEST.md**

Run the final tests while capturing output:

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -m pytest cli_anything/erpnext/tests -v --tb=no | Tee-Object -FilePath .\pytest-final-output.txt
```

Append the captured output and coverage notes:

```powershell
$testOutput = Get-Content .\pytest-final-output.txt -Raw
$passCount = ([regex]::Matches($testOutput, ' PASSED')).Count
$failCount = ([regex]::Matches($testOutput, ' FAILED')).Count
$append = @"

## Test Results

````text
$testOutput
````

## Summary Statistics

- Passed: $passCount
- Failed: $failCount

## Coverage Notes

- Unit tests cover core helpers and domain wrappers.
- CLI tests cover JSON command envelopes and command wiring.
- E2E tests cover local ERPNext login, status, schema, and Customer CRUD.
- Destructive accounting, stock, and submitted transaction flows are intentionally not exercised.
"@
Add-Content -Path .\cli_anything\erpnext\tests\TEST.md -Value $append
```

- [ ] **Step 5: Commit final verification docs**

Run:

```powershell
git add erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md erpnext/agent-harness/cli_anything/erpnext/README.md skills/cli-anything-erpnext/SKILL.md erpnext/agent-harness/cli_anything/erpnext/skills/SKILL.md
git commit -m "docs: record erpnext cli verification"
```

## Final Acceptance Checklist

- [ ] `pip install -e .` succeeds from `erpnext/agent-harness`.
- [ ] `cli-anything-erpnext --help` shows all command groups.
- [ ] Running `cli-anything-erpnext` with no subcommand enters the REPL.
- [ ] Every command supports `--json` through the root option.
- [ ] `auth login` works against `http://localhost:8090`.
- [ ] `site status --json` returns a structured envelope.
- [ ] `doctype schema Customer --json` returns metadata.
- [ ] `doc create/get/update/delete Customer` works for a safe test customer.
- [ ] Reports, files, print, workflow, fixture, and method command groups exist and return structured success or structured ERPNext errors.
- [ ] Canonical skill exists at `skills/cli-anything-erpnext/SKILL.md`.
- [ ] Packaged skill exists at `erpnext/agent-harness/cli_anything/erpnext/skills/SKILL.md`.
- [ ] `python -m pytest cli_anything/erpnext/tests -v` passes.
- [ ] `CLI_ANYTHING_FORCE_INSTALLED=1 python -m pytest cli_anything/erpnext/tests -v -s` passes.
