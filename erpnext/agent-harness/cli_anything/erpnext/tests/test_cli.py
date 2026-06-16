import json

from click.testing import CliRunner

from cli_anything.erpnext import erpnext_cli
from cli_anything.erpnext.core.config import CliConfig, ConfigStore, Profile
from cli_anything.erpnext.core.errors import FrappeError


def parse_json(result):
    return json.loads(result.stdout)


def save_local_profile(tmp_path, monkeypatch):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    store = ConfigStore()
    store.save(CliConfig(profiles={"local": Profile(name="local", url="http://localhost:8090")}))


def test_site_status_json_uses_service(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli.site_core,
        "site_status",
        lambda client: {"reachable": True, "user": "Administrator"},
    )

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "site", "status"])

    assert result.exit_code == 0
    data = parse_json(result)
    assert data["ok"] is True
    assert data["command"] == "site.status"
    assert data["data"]["user"] == "Administrator"


def test_doctype_required_json(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli.doctype_core,
        "required_fields",
        lambda client, doctype: [{"fieldname": "customer_name"}],
    )

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "doctype", "required", "Customer"])

    assert result.exit_code == 0
    assert parse_json(result)["data"] == [{"fieldname": "customer_name"}]


def test_doc_create_parses_json(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli.document_core,
        "create_doc",
        lambda client, doctype, data: {"name": "CUST-1", **data},
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "doc", "create", "Customer", "--data", '{"customer_name":"Acme"}'],
    )

    assert result.exit_code == 0
    data = parse_json(result)
    assert data["data"]["name"] == "CUST-1"
    assert data["meta"]["doctype"] == "Customer"


def test_url_override_updates_client_and_envelope(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)

    def status(client):
        return {"url": client.base_url}

    monkeypatch.setattr(erpnext_cli.site_core, "site_status", status)

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--url", "http://example.test", "site", "status"],
    )

    assert result.exit_code == 0
    data = parse_json(result)
    assert data["url"] == "http://example.test"
    assert data["data"]["url"] == "http://example.test/"


def test_doc_delete_requires_yes(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(
        erpnext_cli.document_core,
        "delete_doc",
        lambda client, doctype, name: calls.append((doctype, name)),
    )

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "doc", "delete", "Customer", "CUST-1"])

    assert result.exit_code != 0
    assert calls == []


def test_dry_run_doc_delete_does_not_call_service_or_create_client(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(
        erpnext_cli.document_core,
        "delete_doc",
        lambda client, doctype, name: calls.append((doctype, name)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "doc", "delete", "Customer", "CUST-1", "--yes"],
    )

    assert result.exit_code == 0
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is True
    assert data["data"]["dry_run"] is True
    assert data["data"]["would_run"] == "doc.delete"
    assert data["meta"]["dry_run"] is True
    assert data["meta"]["doctype"] == "Customer"
    assert data["meta"]["name"] == "CUST-1"


def test_dry_run_doc_create_validates_json_without_client_or_service(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(
        erpnext_cli.document_core,
        "create_doc",
        lambda client, doctype, data: calls.append((doctype, data)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "doc", "create", "Customer", "--data", "{bad json"],
    )

    assert result.exit_code == 1
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "doc.create"
    assert data["error"]["type"] == "InputError"
    assert "Invalid JSON" in data["error"]["message"]


def test_dry_run_doc_update_validates_json_without_client_or_service(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(
        erpnext_cli.document_core,
        "update_doc",
        lambda client, doctype, name, data: calls.append((doctype, name, data)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "doc", "update", "Customer", "CUST-1", "--data", "{bad json"],
    )

    assert result.exit_code == 1
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "doc.update"
    assert data["error"]["type"] == "InputError"
    assert "Invalid JSON" in data["error"]["message"]


def test_dry_run_doc_set_validates_json_value_without_client_or_service(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(
        erpnext_cli.document_core,
        "set_value",
        lambda client, doctype, name, field, value: calls.append((doctype, name, field, value)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "doc", "set", "Customer", "CUST-1", "payload", "{bad json"],
    )

    assert result.exit_code == 1
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "doc.set"
    assert data["error"]["type"] == "InputError"
    assert "Invalid JSON" in data["error"]["message"]


def test_doc_delete_without_yes_is_local_error_without_client(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "doc", "delete", "Customer", "CUST-1"])

    assert result.exit_code == 1
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "doc.delete"
    assert "--yes" in data["error"]["message"]


def test_frappe_error_uses_error_envelope(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)

    def status(client):
        raise FrappeError("Permission denied", error_type="PermissionError", http_status=403)

    monkeypatch.setattr(erpnext_cli.site_core, "site_status", status)

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "site", "status"])

    assert result.exit_code == 1
    data = parse_json(result)
    assert data["ok"] is False
    assert data["error"]["type"] == "PermissionError"
    assert data["error"]["message"] == "Permission denied"


def test_doc_set_parses_json_string_values_only_when_prefixed(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []

    def set_value(client, doctype, name, field, value):
        calls.append(value)
        return {"name": name, field: value}

    monkeypatch.setattr(erpnext_cli.document_core, "set_value", set_value)

    json_result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "doc", "set", "Customer", "CUST-1", "tags", '["vip"]'],
    )
    raw_result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "doc", "set", "Customer", "CUST-1", "priority", "1"],
    )

    assert json_result.exit_code == 0
    assert raw_result.exit_code == 0
    assert calls == [["vip"], "1"]
