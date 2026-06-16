from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import get_doc


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def workflow_actions(client: ApiClient, doctype: str, name: str) -> Any:
    doc = get_doc(client, doctype, name)
    return _message(client.method("frappe.model.workflow.get_transitions", {"doc": doc}))


def apply_workflow(client: ApiClient, doctype: str, name: str, action: str) -> Any:
    doc = get_doc(client, doctype, name)
    return _message(
        client.method(
            "frappe.model.workflow.apply_workflow",
            {"doc": doc, "action": action},
            http_method="POST",
        )
    )
