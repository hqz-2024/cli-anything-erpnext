from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient


STRUCTURAL_FIELD_TYPES = {"Section Break", "Column Break", "Tab Break", "HTML", "Button"}


def list_doctypes(
    client: ApiClient,
    module: str | None = None,
    custom: bool | None = None,
    table: bool | None = None,
    single: bool | None = None,
) -> list[dict[str, Any]]:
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
