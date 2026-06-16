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
    payload["doctype"] = doctype
    return _message(client.method("frappe.client.insert", {"doc": payload}, http_method="POST"))


def update_doc(client: ApiClient, doctype: str, name: str, data: dict[str, Any]) -> dict[str, Any]:
    existing = get_doc(client, doctype, name)
    payload = dict(existing)
    payload.update(data)
    payload["doctype"] = existing.get("doctype") or doctype
    payload["name"] = existing.get("name") or name
    if "modified" in existing:
        payload["modified"] = existing["modified"]
    else:
        payload.pop("modified", None)
    return _message(client.method("frappe.client.save", {"doc": payload}, http_method="POST"))


def set_value(client: ApiClient, doctype: str, name: str, field: str, value: Any) -> dict[str, Any]:
    return _message(
        client.method(
            "frappe.client.set_value",
            {"doctype": doctype, "name": name, "fieldname": field, "value": value},
            http_method="POST",
        )
    )


def delete_doc(client: ApiClient, doctype: str, name: str) -> Any:
    return _message(client.method("frappe.client.delete", {"doctype": doctype, "name": name}, http_method="POST"))


def rename_doc(client: ApiClient, doctype: str, old_name: str, new_name: str, merge: bool = False) -> str:
    return _message(
        client.method(
            "frappe.client.rename_doc",
            {"doctype": doctype, "old_name": old_name, "new_name": new_name, "merge": merge},
            http_method="POST",
        )
    )


def submit_doc(client: ApiClient, doctype: str, name: str) -> dict[str, Any]:
    return _message(client.method("frappe.client.submit", {"doc": get_doc(client, doctype, name)}, http_method="POST"))


def cancel_doc(client: ApiClient, doctype: str, name: str) -> dict[str, Any]:
    return _message(client.method("frappe.client.cancel", {"doctype": doctype, "name": name}, http_method="POST"))
