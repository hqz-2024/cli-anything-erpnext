import json

import pytest

from cli_anything.erpnext.core.errors import FrappeError, normalize_frappe_error
from cli_anything.erpnext.core.input import load_json_arg
from cli_anything.erpnext.core.output import error_envelope, success_envelope
from cli_anything.erpnext.core.config import ConfigStore, Profile, redact_profile
from cli_anything.erpnext.core.session import ReplState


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


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("[1, 2]", [1, 2]),
        ('"Customer"', "Customer"),
        ("42", 42),
        ("true", True),
        ("null", None),
    ],
)
def test_load_json_arg_reads_inline_json_values(value, expected):
    assert load_json_arg(value) == expected


def test_load_json_arg_raises_clear_error_for_directory(tmp_path):
    with pytest.raises(ValueError, match="JSON path is not a file"):
        load_json_arg(str(tmp_path))


def test_load_json_arg_reports_missing_json_file():
    with pytest.raises(ValueError, match="JSON file not found"):
        load_json_arg("payload.json")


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


def test_normalize_frappe_error_handles_string_server_message():
    payload = {
        "exception": "ValidationError: fallback",
        "_server_messages": "[\"plain server message\"]",
    }

    err = normalize_frappe_error(payload, http_status=417, command="doc.create")

    assert err.error_type == "ValidationError"
    assert err.message == "plain server message"


def test_normalize_frappe_error_handles_raw_dict_server_message():
    payload = {"_server_messages": {"message": "raw dict message"}}

    err = normalize_frappe_error(payload, http_status=417, command="doc.create")

    assert err.message == "raw dict message"


def test_normalize_frappe_error_handles_raw_list_server_message():
    payload = {"_server_messages": [{"message": "raw list dict message"}]}

    err = normalize_frappe_error(payload, http_status=417, command="doc.create")

    assert err.message == "raw list dict message"


def test_normalize_frappe_error_handles_raw_plain_string_server_message():
    payload = {"_server_messages": "plain raw message"}

    err = normalize_frappe_error(payload, http_status=417, command="doc.create")

    assert err.message == "plain raw message"


def test_normalize_frappe_error_handles_unknown_server_message_shape():
    payload = {"_server_messages": [123], "message": "fallback message"}

    err = normalize_frappe_error(payload, http_status=417, command="doc.create")

    assert err.message == "fallback message"


def test_normalize_frappe_error_strips_colon_exception_type_without_module():
    payload = {"exception": "ValidationError: Missing required field"}

    err = normalize_frappe_error(payload, http_status=417, command="doc.create")

    assert err.error_type == "ValidationError"
    assert "Missing required field" in err.message


def test_lock_conflict_suggestion_does_not_promise_retry_yet():
    err = normalize_frappe_error(
        {"exc_type": "QueryDeadlockError", "exception": "Record has changed since last read"},
        http_status=500,
        command="doc.update",
    )

    assert "transient lock conflict" in err.suggestion.lower()
    assert "automatically retries" not in err.suggestion.lower()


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


def test_config_store_resets_missing_active_profile_to_local(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"active_profile": "missing", "profiles": {}}), encoding="utf-8")

    loaded = ConfigStore(path).load()

    assert loaded.active_profile == "local"
    assert loaded.profiles["local"].url == "http://localhost:8090"


def test_config_store_treats_empty_or_malformed_config_as_default(tmp_path):
    empty = tmp_path / "empty.json"
    empty.write_text("", encoding="utf-8")
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{bad", encoding="utf-8")

    assert ConfigStore(empty).load().active_profile == "local"
    assert ConfigStore(malformed).load().active_profile == "local"


def test_repl_state_treats_empty_or_malformed_session_as_default(tmp_path):
    empty = tmp_path / "empty-session.json"
    empty.write_text("", encoding="utf-8")
    malformed = tmp_path / "malformed-session.json"
    malformed.write_text("{bad", encoding="utf-8")

    assert ReplState.load(empty).active_profile == "local"
    assert ReplState.load(malformed).active_profile == "local"


def test_redact_profile_redacts_all_cookie_values():
    profile = Profile(
        name="local",
        url="http://localhost:8090",
        cookies={"sid": "abc", "csrf_token": "secret"},
    )

    redacted = redact_profile(profile)

    assert redacted["cookies"] == {"sid": "***", "csrf_token": "***"}


def test_locked_save_json_uses_atomic_replace(tmp_path):
    path = tmp_path / "nested" / "config.json"
    store = ConfigStore(path)
    config = store.load()
    store.save(config)

    assert json.loads(path.read_text(encoding="utf-8"))["active_profile"] == "local"
    assert not list(path.parent.glob("*.tmp"))
