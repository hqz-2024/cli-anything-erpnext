from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import create_doc, get_doc, submit_doc


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def validate_fixture_docs(docs: Any) -> list[dict[str, Any]]:
    if not isinstance(docs, list):
        raise ValueError("Expected a JSON list.")
    validated: list[dict[str, Any]] = []
    for index, doc in enumerate(docs):
        if not isinstance(doc, dict) or not doc.get("doctype"):
            raise ValueError(f"Fixture document at index {index} must be an object with doctype.")
        validated.append(doc)
    return validated


def export_fixture(
    client: ApiClient,
    doctype: str,
    filters: dict[str, Any] | list[Any] | None = None,
    page_length: int = 500,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    start = 0
    while True:
        args: dict[str, Any] = {
            "doctype": doctype,
            "fields": ["name"],
            "limit_start": start,
            "limit_page_length": page_length,
        }
        if filters is not None:
            args["filters"] = filters
        page = _message(client.method("frappe.client.get_list", args))
        if not page:
            break
        rows.extend(page)
        if len(page) < page_length:
            break
        start += page_length
    return [get_doc(client, doctype, row["name"]) for row in rows]


def import_fixture(client: ApiClient, docs: list[dict[str, Any]], submit: bool = False) -> list[dict[str, Any]]:
    imported: list[dict[str, Any]] = []
    for doc in validate_fixture_docs(docs):
        doctype = doc["doctype"]
        created = create_doc(client, doctype, doc)
        if submit:
            name = created.get("name") or doc.get("name")
            if not name:
                raise ValueError("Submitted fixture document is missing name.")
            created = submit_doc(client, doctype, name)
        imported.append(created)
    return imported
