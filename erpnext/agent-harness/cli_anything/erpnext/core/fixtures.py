from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import create_doc, get_doc, list_docs, submit_doc


def export_fixture(
    client: ApiClient,
    doctype: str,
    filters: dict[str, Any] | list[Any] | None = None,
) -> list[dict[str, Any]]:
    rows = list_docs(client, doctype, fields=["name"], filters=filters, limit=500)
    return [get_doc(client, doctype, row["name"]) for row in rows]


def import_fixture(client: ApiClient, docs: list[dict[str, Any]], submit: bool = False) -> list[dict[str, Any]]:
    imported: list[dict[str, Any]] = []
    for doc in docs:
        doctype = doc.get("doctype")
        if not doctype:
            raise ValueError("Fixture document is missing doctype.")
        created = create_doc(client, doctype, doc)
        if submit:
            name = created.get("name") or doc.get("name")
            if not name:
                raise ValueError("Submitted fixture document is missing name.")
            created = submit_doc(client, doctype, name)
        imported.append(created)
    return imported
