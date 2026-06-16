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
