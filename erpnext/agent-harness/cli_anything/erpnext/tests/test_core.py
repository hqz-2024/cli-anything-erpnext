import json

import pytest
import requests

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
        suggestion="Run: cli-anything-erpnext --json doctype required Customer",
    )

    result = error_envelope("doc.create", err, profile="local", url="http://localhost:8090")

    assert result["ok"] is False
    assert result["error"]["type"] == "ValidationError"
    assert result["error"]["http_status"] == 417
    assert "cli-anything-erpnext --json doctype required Customer" in result["error"]["suggestion"]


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


def test_error_suggestions_use_root_json_option_and_implemented_commands():
    validation = normalize_frappe_error(
        {"exc_type": "ValidationError", "message": "Missing required field"},
        http_status=417,
        command="doc.create",
    )
    permission = normalize_frappe_error(
        {"exc_type": "PermissionError", "message": "Permission denied"},
        http_status=403,
        command="doc.get",
    )
    missing = normalize_frappe_error(
        {"exc_type": "DoesNotExistError", "message": "Customer does not exist"},
        http_status=404,
        command="doc.get",
    )

    assert "cli-anything-erpnext --json doctype required <DocType>" in validation.suggestion
    assert "cli-anything-erpnext --json site status" in permission.suggestion
    assert "auth whoami" not in permission.suggestion
    assert "cli-anything-erpnext --json doctype list" in missing.suggestion
    assert "cli-anything-erpnext --json doc list <DocType>" in missing.suggestion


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


from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.auth import login, whoami
from cli_anything.erpnext.core.site import site_status


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text="", headers=None, json_error=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self._json_error = json_error
        self.text = text or json.dumps(self._payload)
        self.cookies = {"sid": "abc"}
        self.headers = headers if headers is not None else {"content-type": "application/json"}
        self.content = self.text.encode("utf-8")

    def json(self):
        if self._json_error:
            raise self._json_error
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.headers = {}
        self.cookies = {}

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        return response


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
    assert updated.auth_type == "session"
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


def test_api_client_wraps_request_exception_and_retries():
    session = FakeSession([
        requests.Timeout("timed out"),
        requests.ConnectionError("still down"),
    ])
    client = ApiClient("http://localhost:8090", session=session, retry_attempts=2, retry_sleep=0)

    with pytest.raises(FrappeError) as err:
        client.method("ping")

    assert err.value.error_type == "NetworkError"
    assert err.value.http_status is None
    assert "still down" in err.value.message
    assert len(session.calls) == 2


def test_api_client_sends_default_timeout():
    session = FakeSession([FakeResponse(payload={"message": "pong"})])
    client = ApiClient("http://localhost:8090", session=session)

    client.method("ping")

    timeout = session.calls[0][2]["timeout"]
    assert timeout is not None
    assert isinstance(timeout, (int, float))
    assert timeout > 0


def test_api_client_preserves_explicit_timeout():
    session = FakeSession([FakeResponse(payload={"message": "pong"})])
    client = ApiClient("http://localhost:8090", session=session)

    client.request("GET", "/api/method/ping", timeout=1.5)

    assert session.calls[0][2]["timeout"] == 1.5


def test_api_method_post_sends_nested_args_as_json_body():
    session = FakeSession([FakeResponse(payload={"message": "ok"})])
    client = ApiClient("http://localhost:8090", session=session)
    args = {"filters": [["Customer", "name", "=", "Acme"]], "fields": ["name"]}

    assert client.method("frappe.client.get_list", args=args, http_method="POST") == {"message": "ok"}

    method, url, kwargs = session.calls[0]
    assert method == "POST"
    assert url == "http://localhost:8090/api/method/frappe.client.get_list"
    assert kwargs["json"] == args
    assert "data" not in kwargs


def test_get_resource_quotes_doctype_and_name_path_segments():
    session = FakeSession([FakeResponse(payload={"data": {"name": "SINV/001?#"}})])
    client = ApiClient("http://localhost:8090", session=session)

    client.get_resource("Sales Invoice", "SINV/001?#")

    assert session.calls[0][1] == "http://localhost:8090/api/resource/Sales%20Invoice/SINV%2F001%3F%23"


def test_api_client_preserves_base_url_path_prefix():
    session = FakeSession([FakeResponse(payload={"message": "pong"})])
    client = ApiClient("http://example.test/frappe", session=session)

    client.method("ping")

    assert session.calls[0][1] == "http://example.test/frappe/api/method/ping"


@pytest.mark.parametrize(
    "payload",
    [
        {"message": "Lock wait timeout exceeded; try restarting transaction"},
        {"exc_type": "OperationalError", "message": "Deadlock found when trying to get lock"},
    ],
)
def test_api_client_retries_transient_lock_errors_by_message(payload):
    session = FakeSession([
        FakeResponse(status_code=500, payload=payload),
        FakeResponse(payload={"message": "ok"}),
    ])
    client = ApiClient("http://localhost:8090", session=session, retry_sleep=0)

    assert client.method("ping") == {"message": "ok"}
    assert len(session.calls) == 2


def test_api_client_raises_protocol_error_for_non_json_2xx_response():
    session = FakeSession([
        FakeResponse(
            status_code=200,
            text="<html>login</html>",
            headers={"content-type": "text/html"},
            json_error=ValueError("No JSON could be decoded"),
        )
    ])
    client = ApiClient("http://localhost:8090", session=session)

    with pytest.raises(FrappeError) as err:
        client.method("ping")

    assert err.value.error_type == "ProtocolError"
    assert err.value.http_status == 200
    assert "non-json" in err.value.message.lower()


def test_whoami_raises_structured_error_without_message():
    session = FakeSession([FakeResponse(payload={})])
    client = ApiClient("http://localhost:8090", session=session)

    with pytest.raises(FrappeError) as err:
        whoami(client)

    assert err.value.error_type == "ProtocolError"
    assert "message" in err.value.message


from cli_anything.erpnext.core.document import (
    cancel_doc,
    count_docs,
    create_doc,
    delete_doc,
    get_doc,
    list_docs,
    rename_doc,
    set_value,
    submit_doc,
    update_doc,
)
from cli_anything.erpnext.core.doctype import list_doctypes, required_fields, schema
from cli_anything.erpnext.core.files import delete_file, list_attachments, upload_file
from cli_anything.erpnext.core.fixtures import export_fixture, import_fixture
from cli_anything.erpnext.core.methods import call_method, describe_method
from cli_anything.erpnext.core.printing import print_formats, print_html, write_output
from cli_anything.erpnext.core.reports import export_report_csv, list_reports, run_report
from cli_anything.erpnext.core.workflow import apply_workflow, workflow_actions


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

    def request(self, method, path, **kwargs):
        self.calls.append(("request", method, path, kwargs))
        return self.responses.pop(0)


def test_call_method_delegates_to_client():
    client = RecordingClient([{"message": {"ok": True}}])

    assert call_method(client, "frappe.ping", {"x": 1}, "POST") == {"ok": True}


def test_describe_method_returns_agent_call_hint():
    result = describe_method("frappe.ping")

    assert result["method"] == "frappe.ping"
    assert result["call_command"] == "cli-anything-erpnext --json method call frappe.ping"


def test_list_reports_filters_ref_doctype():
    client = RecordingClient([[{"name": "Customer Ledger"}]])

    result = list_reports(client, ref_doctype="Customer")

    assert result == [{"name": "Customer Ledger"}]
    assert client.calls[0] == (
        "method",
        "frappe.client.get_list",
        {
            "doctype": "Report",
            "fields": ["name", "report_type", "ref_doctype", "disabled"],
            "filters": {"ref_doctype": "Customer"},
            "limit_page_length": 200,
            "order_by": "name asc",
        },
        "GET",
    )


def test_run_report_uses_query_report_endpoint():
    client = RecordingClient([{"message": {"result": [{"customer": "Acme"}]}}])

    result = run_report(client, "Customer Ledger", {"company": "Demo"})

    assert result["result"] == [{"customer": "Acme"}]
    assert client.calls[0][1] == "frappe.desk.query_report.run"


def test_export_report_csv_uses_report_columns(tmp_path):
    path = tmp_path / "report.csv"
    data = {
        "columns": [{"fieldname": "customer"}, {"fieldname": "balance"}],
        "result": [{"customer": "Acme", "balance": 10, "ignored": "x"}],
    }

    result = export_report_csv(data, path)

    assert result == str(path)
    assert path.read_text(encoding="utf-8").splitlines() == ["customer,balance", "Acme,10"]


def test_export_report_csv_maps_positional_rows_to_columns(tmp_path):
    path = tmp_path / "report.csv"
    data = {
        "columns": [{"fieldname": "customer"}, {"fieldname": "balance"}],
        "result": [["Acme", 10], ("Beta", 20)],
    }

    result = export_report_csv(data, path)

    assert result == str(path)
    assert path.read_text(encoding="utf-8").splitlines() == ["customer,balance", "Acme,10", "Beta,20"]


def test_list_attachments_filters_file_doctype():
    client = RecordingClient([[{"name": "FILE-1"}]])

    result = list_attachments(client, "Customer", "CUST-1")

    assert result == [{"name": "FILE-1"}]


def test_upload_file_sends_multipart_request(tmp_path):
    path = tmp_path / "note.txt"
    path.write_text("hello", encoding="utf-8")
    client = RecordingClient([{"message": {"file_url": "/files/note.txt"}}])

    result = upload_file(client, path, doctype="Customer", docname="CUST-1", is_private=True)

    assert result == {"file_url": "/files/note.txt"}
    method, url, kwargs = client.calls[0][1:]
    assert method == "POST"
    assert url == "/api/method/upload_file"
    assert kwargs["command"] == "file.upload"
    assert kwargs["data"] == {"doctype": "Customer", "docname": "CUST-1", "is_private": 1}
    assert kwargs["files"]["file"][0] == "note.txt"


def test_delete_file_delegates_to_file_doc_delete():
    client = RecordingClient([{"message": None}])

    assert delete_file(client, "FILE-1") is None
    assert client.calls[0] == (
        "method",
        "frappe.client.delete",
        {"doctype": "File", "name": "FILE-1"},
        "POST",
    )


def test_print_formats_lists_enabled_formats_for_doctype():
    client = RecordingClient([[{"name": "Standard"}]])

    result = print_formats(client, "Sales Invoice")

    assert result == [{"name": "Standard"}]
    assert client.calls[0][2]["filters"] == {"doc_type": "Sales Invoice", "disabled": 0}


def test_print_html_calls_printview_endpoint():
    client = RecordingClient([{"message": "<html>Invoice</html>"}])

    result = print_html(client, "Sales Invoice", "SINV-1", "Standard")

    assert "Invoice" in result
    assert client.calls[0] == (
        "method",
        "frappe.www.printview.get_html_and_style",
        {"doc": "Sales Invoice", "name": "SINV-1", "print_format": "Standard"},
        "GET",
    )


def test_print_html_combines_printview_html_and_style_message():
    client = RecordingClient([{"message": {"html": "<main>Invoice</main>", "style": ".print { color: red; }"}}])

    result = print_html(client, "Sales Invoice", "SINV-1", None)

    assert isinstance(result, str)
    assert "<style>.print { color: red; }</style>" in result
    assert "<main>Invoice</main>" in result
    assert client.calls[0][2] == {"doc": "Sales Invoice", "name": "SINV-1", "print_format": "Standard"}


def test_write_output_writes_text_and_bytes(tmp_path):
    text_path = tmp_path / "invoice.html"
    bytes_path = tmp_path / "invoice.pdf"

    assert write_output(text_path, "<html>Invoice</html>") == str(text_path)
    assert write_output(bytes_path, b"%PDF-") == str(bytes_path)

    assert text_path.read_text(encoding="utf-8") == "<html>Invoice</html>"
    assert bytes_path.read_bytes() == b"%PDF-"


def test_workflow_actions_get_transitions_for_document():
    client = RecordingClient([
        {"message": {"doctype": "Expense Claim", "name": "DOC-1"}},
        {"message": [{"action": "Approve"}]},
    ])

    result = workflow_actions(client, "Expense Claim", "DOC-1")

    assert result == [{"action": "Approve"}]
    assert client.calls[1] == (
        "method",
        "frappe.model.workflow.get_transitions",
        {"doc": {"doctype": "Expense Claim", "name": "DOC-1"}},
        "GET",
    )


def test_apply_workflow_calls_workflow_method():
    client = RecordingClient([
        {"message": {"doctype": "Expense Claim", "name": "DOC-1"}},
        {"message": {"name": "DOC-1", "workflow_state": "Approved"}},
    ])

    result = apply_workflow(client, "Expense Claim", "DOC-1", "Approve")

    assert result["workflow_state"] == "Approved"


def test_export_fixture_uses_document_list():
    client = RecordingClient([[{"name": "CUST-1"}], {"message": {"name": "CUST-1", "doctype": "Customer"}}])

    result = export_fixture(client, "Customer", filters=None)

    assert result == [{"name": "CUST-1", "doctype": "Customer"}]


def test_export_fixture_paginates_before_fetching_documents():
    client = RecordingClient([
        [{"name": "CUST-1"}, {"name": "CUST-2"}],
        [{"name": "CUST-3"}],
        {"message": {"name": "CUST-1", "doctype": "Customer"}},
        {"message": {"name": "CUST-2", "doctype": "Customer"}},
        {"message": {"name": "CUST-3", "doctype": "Customer"}},
    ])

    result = export_fixture(client, "Customer", filters={"disabled": 0}, page_length=2)

    assert [doc["name"] for doc in result] == ["CUST-1", "CUST-2", "CUST-3"]
    assert client.calls[:2] == [
        (
            "method",
            "frappe.client.get_list",
            {
                "doctype": "Customer",
                "fields": ["name"],
                "filters": {"disabled": 0},
                "limit_start": 0,
                "limit_page_length": 2,
            },
            "GET",
        ),
        (
            "method",
            "frappe.client.get_list",
            {
                "doctype": "Customer",
                "fields": ["name"],
                "filters": {"disabled": 0},
                "limit_start": 2,
                "limit_page_length": 2,
            },
            "GET",
        ),
    ]


def test_import_fixture_creates_and_optionally_submits_docs():
    client = RecordingClient([
        {"message": {"name": "SINV-1", "doctype": "Sales Invoice"}},
        {"message": {"name": "SINV-1", "doctype": "Sales Invoice"}},
        {"message": {"name": "SINV-1", "doctype": "Sales Invoice", "docstatus": 1}},
    ])

    result = import_fixture(client, [{"doctype": "Sales Invoice", "name": "SINV-1"}], submit=True)

    assert result == [{"name": "SINV-1", "doctype": "Sales Invoice", "docstatus": 1}]
    assert client.calls[0] == (
        "method",
        "frappe.client.insert",
        {"doc": {"doctype": "Sales Invoice", "name": "SINV-1"}},
        "POST",
    )


def test_import_fixture_validates_all_docs_before_creating_anything():
    client = RecordingClient([{"message": {"name": "CUST-1", "doctype": "Customer"}}])

    with pytest.raises(ValueError, match="doctype"):
        import_fixture(client, [{"doctype": "Customer", "name": "CUST-1"}, "bad"], submit=False)

    assert client.calls == []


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
        {"message": {"name": "CUST-1", "customer_name": "Acme", "territory": "All Territories"}},
        {"message": {"name": "CUST-1", "customer_name": "Acme 2"}},
        {"message": None},
    ])

    assert create_doc(client, "Customer", {"customer_name": "Acme"})["name"] == "CUST-1"
    assert get_doc(client, "Customer", "CUST-1")["customer_name"] == "Acme"
    assert update_doc(client, "Customer", "CUST-1", {"customer_name": "Acme 2"})["customer_name"] == "Acme 2"
    assert delete_doc(client, "Customer", "CUST-1") is None
    assert client.calls == [
        (
            "method",
            "frappe.client.insert",
            {"doc": {"customer_name": "Acme", "doctype": "Customer"}},
            "POST",
        ),
        ("method", "frappe.client.get", {"doctype": "Customer", "name": "CUST-1"}, "GET"),
        ("method", "frappe.client.get", {"doctype": "Customer", "name": "CUST-1"}, "GET"),
        (
            "method",
            "frappe.client.save",
            {
                "doc": {
                    "name": "CUST-1",
                    "customer_name": "Acme 2",
                    "territory": "All Territories",
                    "doctype": "Customer",
                }
            },
            "POST",
        ),
        ("method", "frappe.client.delete", {"doctype": "Customer", "name": "CUST-1"}, "POST"),
    ]


def test_update_doc_fetches_existing_doc_before_save_when_not_cached():
    client = RecordingClient([
        {"message": {"name": "CUST-1", "customer_name": "Acme", "territory": "All Territories"}},
        {"message": {"name": "CUST-1", "customer_name": "Acme 2", "territory": "All Territories"}},
    ])

    result = update_doc(client, "Customer", "CUST-1", {"customer_name": "Acme 2"})

    assert result["territory"] == "All Territories"
    assert client.calls == [
        ("method", "frappe.client.get", {"doctype": "Customer", "name": "CUST-1"}, "GET"),
        (
            "method",
            "frappe.client.save",
            {
                "doc": {
                    "name": "CUST-1",
                    "customer_name": "Acme 2",
                    "territory": "All Territories",
                    "doctype": "Customer",
                }
            },
            "POST",
        ),
    ]


def test_update_doc_fetches_fresh_doc_even_after_get_doc():
    client = RecordingClient([
        {"message": {"name": "CUST-1", "customer_name": "Cached", "territory": "Old"}},
        {"message": {"name": "CUST-1", "customer_name": "Fresh", "territory": "New"}},
        {"message": {"name": "CUST-1", "customer_name": "Acme 2", "territory": "New"}},
    ])

    assert get_doc(client, "Customer", "CUST-1")["territory"] == "Old"
    result = update_doc(client, "Customer", "CUST-1", {"customer_name": "Acme 2"})

    assert result["territory"] == "New"
    assert client.calls == [
        ("method", "frappe.client.get", {"doctype": "Customer", "name": "CUST-1"}, "GET"),
        ("method", "frappe.client.get", {"doctype": "Customer", "name": "CUST-1"}, "GET"),
        (
            "method",
            "frappe.client.save",
            {
                "doc": {
                    "name": "CUST-1",
                    "customer_name": "Acme 2",
                    "territory": "New",
                    "doctype": "Customer",
                }
            },
            "POST",
        ),
    ]


def test_create_doc_command_doctype_overrides_payload_doctype():
    client = RecordingClient([{"message": {"name": "CUST-1", "doctype": "Customer"}}])

    result = create_doc(client, "Customer", {"doctype": "Supplier", "customer_name": "Acme"})

    assert result["doctype"] == "Customer"
    assert client.calls == [
        (
            "method",
            "frappe.client.insert",
            {"doc": {"doctype": "Customer", "customer_name": "Acme"}},
            "POST",
        )
    ]


def test_update_doc_protects_fresh_identity_and_concurrency_fields():
    client = RecordingClient([
        {
            "message": {
                "name": "CUST-1",
                "doctype": "Customer",
                "modified": "fresh",
                "customer_name": "Acme",
            }
        },
        {
            "message": {
                "name": "CUST-1",
                "doctype": "Customer",
                "modified": "fresh",
                "customer_name": "Updated",
            }
        },
    ])

    result = update_doc(
        client,
        "Customer",
        "CUST-1",
        {"name": "OTHER", "doctype": "Supplier", "modified": "stale", "customer_name": "Updated"},
    )

    assert result["customer_name"] == "Updated"
    assert client.calls == [
        ("method", "frappe.client.get", {"doctype": "Customer", "name": "CUST-1"}, "GET"),
        (
            "method",
            "frappe.client.save",
            {
                "doc": {
                    "name": "CUST-1",
                    "doctype": "Customer",
                    "modified": "fresh",
                    "customer_name": "Updated",
                }
            },
            "POST",
        ),
    ]


def test_count_set_rename_submit_cancel_doc_wrapper_shapes():
    client = RecordingClient([
        {"message": "3"},
        {"message": {"name": "CUST-1", "disabled": 1}},
        {"message": "CUST-2"},
        {"message": {"name": "CUST-1", "docstatus": 0}},
        {"message": {"name": "CUST-1", "docstatus": 1}},
        {"message": {"name": "CUST-1", "docstatus": 2}},
    ])

    assert count_docs(client, "Customer", filters={"disabled": 0}) == 3
    assert set_value(client, "Customer", "CUST-1", "disabled", 1)["disabled"] == 1
    assert rename_doc(client, "Customer", "CUST-1", "CUST-2") == "CUST-2"
    assert submit_doc(client, "Customer", "CUST-1")["docstatus"] == 1
    assert cancel_doc(client, "Customer", "CUST-1")["docstatus"] == 2
    assert client.calls == [
        ("method", "frappe.client.get_count", {"doctype": "Customer", "filters": {"disabled": 0}}, "GET"),
        (
            "method",
            "frappe.client.set_value",
            {"doctype": "Customer", "name": "CUST-1", "fieldname": "disabled", "value": 1},
            "POST",
        ),
        (
            "method",
            "frappe.client.rename_doc",
            {"doctype": "Customer", "old_name": "CUST-1", "new_name": "CUST-2", "merge": False},
            "POST",
        ),
        ("method", "frappe.client.get", {"doctype": "Customer", "name": "CUST-1"}, "GET"),
        (
            "method",
            "frappe.client.submit",
            {"doc": {"name": "CUST-1", "docstatus": 0}},
            "POST",
        ),
        ("method", "frappe.client.cancel", {"doctype": "Customer", "name": "CUST-1"}, "POST"),
    ]


def test_list_doctypes_wrapper_shape_and_data_unwrapping():
    client = RecordingClient([
        {"data": [{"name": "Customer", "module": "Selling", "custom": 0, "issingle": 0, "istable": 0}]}
    ])

    result = list_doctypes(client, module="Selling", custom=False, table=False, single=False)

    assert result == [{"name": "Customer", "module": "Selling", "custom": 0, "issingle": 0, "istable": 0}]
    assert client.calls == [
        (
            "get_resource",
            "DocType",
            None,
            {
                "fields": ["name", "module", "custom", "issingle", "istable"],
                "filters": {"module": "Selling", "custom": 0, "istable": 0, "issingle": 0},
                "limit_page_length": 500,
                "order_by": "name asc",
            },
        )
    ]
