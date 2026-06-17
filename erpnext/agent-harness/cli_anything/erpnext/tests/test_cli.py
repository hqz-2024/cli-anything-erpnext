import json
from pathlib import Path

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


def test_method_call_json(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    ConfigStore().save(CliConfig(profiles={"local": Profile(name="local", url="http://localhost:8090")}))
    monkeypatch.setattr(
        erpnext_cli.methods_core,
        "call_method",
        lambda client, dotted_path, args, http_method: {"method": dotted_path, "args": args},
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "method", "call", "frappe.ping", "--args", '{"x":1}', "--method", "POST"],
    )

    assert result.exit_code == 0
    assert parse_json(result)["data"] == {"method": "frappe.ping", "args": {"x": 1}}


def test_report_run_json(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    ConfigStore().save(CliConfig(profiles={"local": Profile(name="local", url="http://localhost:8090")}))
    monkeypatch.setattr(erpnext_cli.reports_core, "run_report", lambda client, report_name, filters: {"result": []})

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "report", "run", "Customer Ledger", "--filters", "{}"],
    )

    assert result.exit_code == 0
    assert parse_json(result)["data"] == {"result": []}


def test_file_upload_json(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    upload_path = tmp_path / "note.txt"
    upload_path.write_text("hello", encoding="utf-8")

    def upload_file(client, path, doctype, docname, is_private):
        return {
            "path": str(path),
            "doctype": doctype,
            "docname": docname,
            "is_private": is_private,
        }

    monkeypatch.setattr(erpnext_cli.files_core, "upload_file", upload_file)

    result = CliRunner().invoke(
        erpnext_cli.cli,
        [
            "--json",
            "file",
            "upload",
            str(upload_path),
            "--doctype",
            "Customer",
            "--docname",
            "CUST-1",
            "--private",
        ],
    )

    assert result.exit_code == 0
    assert parse_json(result)["data"] == {
        "path": str(upload_path),
        "doctype": "Customer",
        "docname": "CUST-1",
        "is_private": True,
    }


def test_file_delete_without_yes_is_local_error_without_client(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "file", "delete", "FILE-1"])

    assert result.exit_code == 1
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "file.delete"
    assert "--yes" in data["error"]["message"]


def test_print_formats_json(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli.printing_core,
        "print_formats",
        lambda client, doctype: [{"name": "Standard", "doc_type": doctype}],
    )

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "print", "formats", "Sales Invoice"])

    assert result.exit_code == 0
    assert parse_json(result)["data"] == [{"name": "Standard", "doc_type": "Sales Invoice"}]


def test_print_html_writes_output(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    out = tmp_path / "invoice.html"
    monkeypatch.setattr(erpnext_cli.printing_core, "print_html", lambda client, doctype, name, print_format: "<html/>")
    monkeypatch.setattr(erpnext_cli.printing_core, "write_output", lambda path, content: str(path))

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "print", "html", "Sales Invoice", "SINV-1", "--format", "Standard", "--out", str(out)],
    )

    assert result.exit_code == 0
    assert parse_json(result)["data"] == {"output": str(out)}


def test_workflow_actions_json(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli.workflow_core,
        "workflow_actions",
        lambda client, doctype, name: [{"action": "Approve"}],
    )

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "workflow", "actions", "Expense Claim", "DOC-1"])

    assert result.exit_code == 0
    assert parse_json(result)["data"] == [{"action": "Approve"}]


def test_fixture_export_writes_json(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    out = tmp_path / "customers.json"
    monkeypatch.setattr(
        erpnext_cli.fixtures_core,
        "export_fixture",
        lambda client, doctype, filters: [{"doctype": doctype, "name": "CUST-1"}],
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "fixture", "export", "Customer", "--filters", "{}", "--out", str(out)],
    )

    assert result.exit_code == 0
    assert parse_json(result)["data"] == {"output": str(out), "count": 1}
    assert json.loads(out.read_text(encoding="utf-8")) == [{"doctype": "Customer", "name": "CUST-1"}]


def test_dry_run_method_call_validates_args_without_client_or_service(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(
        erpnext_cli.methods_core,
        "call_method",
        lambda client, dotted_path, args, http_method: calls.append((dotted_path, args, http_method)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "method", "call", "frappe.ping", "--args", "{bad json", "--method", "POST"],
    )

    assert result.exit_code == 1
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "method.call"
    assert data["error"]["type"] == "InputError"
    assert "Invalid JSON" in data["error"]["message"]


def test_dry_run_method_call_get_does_not_call_service_or_create_client(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(
        erpnext_cli.methods_core,
        "call_method",
        lambda client, dotted_path, args, http_method: calls.append((dotted_path, args, http_method)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "method", "call", "frappe.ping", "--args", "{}"],
    )

    assert result.exit_code == 0
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is True
    assert data["data"] == {"dry_run": True, "would_run": "method.call"}
    assert data["meta"]["dry_run"] is True


def test_flow_purchase_order_dry_run_validates_business_input_without_client(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        [
            "--json",
            "--dry-run",
            "flow",
            "purchase-order",
            "create-from-bom",
            "BOM-1",
            "--supplier",
            "Battery Supplier",
            "--company",
            "Demo Company",
            "--schedule-date",
            "2026-06-30",
            "--qty",
            "1",
            "--warehouse",
            "Stores - DC",
            "--item-rates",
            '{"CELL-001":12.5}',
        ],
    )

    assert result.exit_code == 0
    data = parse_json(result)
    assert data["ok"] is True
    assert data["command"] == "flow.purchase_order.create_from_bom"
    assert data["data"]["dry_run"] is True
    assert data["data"]["validated_input"]["bom"] == "BOM-1"
    assert "purchase-receipt receive-from-po" in data["data"]["next"]["command_template"]


def test_flow_stock_entry_transfer_wires_submit_and_warehouses(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    calls = []

    def transfer(client, work_order, qty, source_warehouse, target_warehouse, submit):
        calls.append((work_order, qty, source_warehouse, target_warehouse, submit))
        return {"document": {"doctype": "Stock Entry", "name": "STE-1", "docstatus": 1}}

    monkeypatch.setattr(erpnext_cli.flows_core, "transfer_for_manufacture", transfer)

    result = CliRunner().invoke(
        erpnext_cli.cli,
        [
            "--json",
            "flow",
            "stock-entry",
            "transfer-for-manufacture",
            "WO-1",
            "--qty",
            "2",
            "--source-warehouse",
            "Stores - DC",
            "--target-warehouse",
            "WIP - DC",
            "--submit",
        ],
    )

    assert result.exit_code == 0
    assert calls == [("WO-1", 2.0, "Stores - DC", "WIP - DC", True)]
    assert parse_json(result)["data"]["document"]["name"] == "STE-1"


def test_dry_run_report_export_does_not_write_or_create_client(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    out = tmp_path / "ledger.json"
    calls = []
    monkeypatch.setattr(
        erpnext_cli.reports_core,
        "run_report",
        lambda client, report_name, filters: calls.append((report_name, filters)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "report", "export", "Customer Ledger", "--filters", "{}", "--out", str(out)],
    )

    assert result.exit_code == 0
    assert calls == []
    assert not out.exists()
    assert parse_json(result)["data"] == {"dry_run": True, "would_run": "report.export"}


def test_dry_run_print_html_out_does_not_write_or_create_client(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    out = tmp_path / "invoice.html"
    calls = []
    monkeypatch.setattr(
        erpnext_cli.printing_core,
        "print_html",
        lambda client, doctype, name, print_format: calls.append((doctype, name, print_format)),
    )
    monkeypatch.setattr(
        erpnext_cli.printing_core,
        "write_output",
        lambda path, content: calls.append((path, content)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "print", "html", "Sales Invoice", "SINV-1", "--out", str(out)],
    )

    assert result.exit_code == 0
    assert calls == []
    assert not out.exists()
    assert parse_json(result)["data"] == {"dry_run": True, "would_run": "print.html"}


def test_dry_run_fixture_export_does_not_write_or_create_client(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    out = tmp_path / "customers.json"
    calls = []
    monkeypatch.setattr(
        erpnext_cli.fixtures_core,
        "export_fixture",
        lambda client, doctype, filters: calls.append((doctype, filters)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        ["--json", "--dry-run", "fixture", "export", "Customer", "--filters", "{}", "--out", str(out)],
    )

    assert result.exit_code == 0
    assert calls == []
    assert not out.exists()
    assert parse_json(result)["data"] == {"dry_run": True, "would_run": "fixture.export"}


def test_dry_run_fixture_import_validates_list_without_client_or_service(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    path = tmp_path / "fixture.json"
    path.write_text('{"doctype": "Customer"}', encoding="utf-8")
    calls = []
    monkeypatch.setattr(
        erpnext_cli.fixtures_core,
        "import_fixture",
        lambda client, docs, submit: calls.append((docs, submit)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "--dry-run", "fixture", "import", str(path)])

    assert result.exit_code == 1
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "fixture.import"
    assert data["error"]["type"] == "InputError"
    assert "Expected a JSON list" in data["error"]["message"]


def test_dry_run_fixture_import_validates_each_doc_without_client_or_service(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    path = tmp_path / "fixture.json"
    calls = []
    monkeypatch.setattr(
        erpnext_cli.fixtures_core,
        "import_fixture",
        lambda client, docs, submit: calls.append((docs, submit)),
    )
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    path.write_text('[{"doctype": "Customer"}, "bad"]', encoding="utf-8")
    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "--dry-run", "fixture", "import", str(path)])

    assert result.exit_code == 1
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "fixture.import"
    assert data["error"]["type"] == "InputError"
    assert "doctype" in data["error"]["message"]

    path.write_text('[{"name": "CUST-1"}]', encoding="utf-8")
    result = CliRunner().invoke(erpnext_cli.cli, ["--json", "--dry-run", "fixture", "import", str(path)])

    assert result.exit_code == 1
    assert calls == []
    data = parse_json(result)
    assert data["ok"] is False
    assert data["command"] == "fixture.import"
    assert data["error"]["type"] == "InputError"
    assert "doctype" in data["error"]["message"]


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
    canonical_text = canonical.read_text(encoding="utf-8")
    packaged_text = packaged.read_text(encoding="utf-8")
    assert canonical_text == packaged_text
    assert "name: cli-anything-erpnext" in canonical_text
    assert "cli-anything-erpnext --json auth login" in canonical_text
    assert "flow purchase-order create-from-bom" in canonical_text
    assert "Never invent them" in canonical_text
    assert "planned for the next implementation" not in canonical_text


def test_auth_login_saves_profile(monkeypatch, tmp_path):
    monkeypatch.setenv("ERPNEXT_CLI_HOME", str(tmp_path))
    clients = []

    class FakeClient:
        def __init__(self, base_url, profile=None):
            self.base_url = base_url
            self.profile = profile
            clients.append(self)

    def fake_login(client, profile, user, password):
        assert client.base_url == "http://erp.example.test"
        assert profile.name == "demo"
        assert profile.url == "http://erp.example.test"
        assert user == "Administrator"
        assert password == "admin"
        profile.user = user
        profile.auth_type = "session"
        profile.cookies = {"sid": "abc"}
        return profile

    monkeypatch.setattr(erpnext_cli, "ApiClient", FakeClient)
    monkeypatch.setattr(erpnext_cli.auth_core, "login", fake_login)

    result = CliRunner().invoke(
        erpnext_cli.cli,
        [
            "--json",
            "auth",
            "login",
            "--url",
            "http://erp.example.test",
            "--user",
            "Administrator",
            "--password",
            "admin",
            "--profile",
            "demo",
        ],
    )

    assert result.exit_code == 0
    assert len(clients) == 1
    data = parse_json(result)
    assert data["command"] == "auth.login"
    assert data["data"]["active_profile"] == "demo"
    assert data["data"]["profile"]["cookies"] == {"sid": "***"}
    config = ConfigStore().load()
    assert config.active_profile == "demo"
    assert config.profiles["demo"].cookies == {"sid": "abc"}


def test_auth_token_profiles_and_use_manage_profiles(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)

    token = CliRunner().invoke(
        erpnext_cli.cli,
        [
            "--json",
            "auth",
            "token",
            "--url",
            "https://erp.example.test",
            "--api-key",
            "key",
            "--api-secret",
            "secret",
            "--profile",
            "remote",
        ],
    )
    profiles = CliRunner().invoke(erpnext_cli.cli, ["--json", "auth", "profiles"])
    use_local = CliRunner().invoke(erpnext_cli.cli, ["--json", "auth", "use", "local"])

    assert token.exit_code == 0
    assert parse_json(token)["data"]["profile"]["api_key"] == "k***"
    assert profiles.exit_code == 0
    profiles_data = parse_json(profiles)["data"]
    assert profiles_data["active_profile"] == "remote"
    assert profiles_data["profiles"]["remote"]["api_secret"] == "***"
    assert use_local.exit_code == 0
    assert ConfigStore().load().active_profile == "local"


def test_dry_run_auth_login_does_not_create_client_or_save(monkeypatch, tmp_path):
    save_local_profile(tmp_path, monkeypatch)
    monkeypatch.setattr(
        erpnext_cli,
        "ApiClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("client should not be created")),
    )

    result = CliRunner().invoke(
        erpnext_cli.cli,
        [
            "--json",
            "--dry-run",
            "auth",
            "login",
            "--url",
            "http://erp.example.test",
            "--user",
            "Administrator",
            "--password",
            "admin",
            "--profile",
            "demo",
        ],
    )

    assert result.exit_code == 0
    data = parse_json(result)
    assert data["data"] == {"dry_run": True, "would_run": "auth.login"}
    assert "demo" not in ConfigStore().load().profiles
