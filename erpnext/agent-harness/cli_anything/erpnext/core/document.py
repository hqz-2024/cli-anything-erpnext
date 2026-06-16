from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient


_DOC_CACHE_ATTR = "_cli_anything_erpnext_doc_cache"


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def _doc_cache(client: Any) -> dict[tuple[str, str], dict[str, Any]]:
    cache = getattr(client, _DOC_CACHE_ATTR, None)
    if cache is None:
        cache = {}
        setattr(client, _DOC_CACHE_ATTR, cache)
    return cache


def _remember_doc(client: Any, doctype: str, doc: Any) -> Any:
    if isinstance(doc, dict) and doc.get("name"):
        _doc_cache(client)[(doctype, str(doc["name"]))] = dict(doc)
    return doc


def _cached_doc(client: Any, doctype: str, name: str) -> dict[str, Any] | None:
    doc = _doc_cache(client).get((doctype, name))
    if doc is None:
        return None
    return dict(doc)


def _forget_doc(client: Any, doctype: str, name: str) -> None:
    _doc_cache(client).pop((doctype, name), None)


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
    result = _message(client.method("frappe.client.get", {"doctype": doctype, "name": name}))
    return _remember_doc(client, doctype, result)


def create_doc(client: ApiClient, doctype: str, data: dict[str, Any]) -> dict[str, Any]:
    payload = dict(data)
    payload.setdefault("doctype", doctype)
    result = _message(client.method("frappe.client.insert", {"doc": payload}, http_method="POST"))
    return _remember_doc(client, doctype, result)


def update_doc(client: ApiClient, doctype: str, name: str, data: dict[str, Any]) -> dict[str, Any]:
    existing = _cached_doc(client, doctype, name)
    if existing is None:
        existing = get_doc(client, doctype, name)
    payload = dict(existing)
    payload.update(data)
    payload.setdefault("doctype", doctype)
    payload.setdefault("name", name)
    result = _message(client.method("frappe.client.save", {"doc": payload}, http_method="POST"))
    return _remember_doc(client, doctype, result)


def set_value(client: ApiClient, doctype: str, name: str, field: str, value: Any) -> dict[str, Any]:
    result = _message(
        client.method(
            "frappe.client.set_value",
            {"doctype": doctype, "name": name, "fieldname": field, "value": value},
            http_method="POST",
        )
    )
    return _remember_doc(client, doctype, result)


def delete_doc(client: ApiClient, doctype: str, name: str) -> Any:
    result = _message(client.method("frappe.client.delete", {"doctype": doctype, "name": name}, http_method="POST"))
    _forget_doc(client, doctype, name)
    return result


def rename_doc(client: ApiClient, doctype: str, old_name: str, new_name: str, merge: bool = False) -> str:
    result = _message(
        client.method(
            "frappe.client.rename_doc",
            {"doctype": doctype, "old_name": old_name, "new_name": new_name, "merge": merge},
            http_method="POST",
        )
    )
    _forget_doc(client, doctype, old_name)
    return result


def submit_doc(client: ApiClient, doctype: str, name: str) -> dict[str, Any]:
    result = _message(client.method("frappe.client.submit", {"doc": get_doc(client, doctype, name)}, http_method="POST"))
    return _remember_doc(client, doctype, result)


def cancel_doc(client: ApiClient, doctype: str, name: str) -> dict[str, Any]:
    result = _message(client.method("frappe.client.cancel", {"doctype": doctype, "name": name}, http_method="POST"))
    return _remember_doc(client, doctype, result)
