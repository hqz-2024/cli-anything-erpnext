from __future__ import annotations

from pathlib import Path
from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import delete_doc, list_docs


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def list_attachments(client: ApiClient, doctype: str, docname: str) -> list[dict[str, Any]]:
    return list_docs(
        client,
        "File",
        fields=["name", "file_name", "file_url", "is_private"],
        filters={"attached_to_doctype": doctype, "attached_to_name": docname},
        limit=200,
    )


def upload_file(
    client: ApiClient,
    path: str | Path,
    doctype: str | None = None,
    docname: str | None = None,
    is_private: bool = False,
) -> Any:
    source = Path(path)
    data: dict[str, Any] = {"is_private": int(is_private)}
    if doctype:
        data["doctype"] = doctype
    if docname:
        data["docname"] = docname

    with source.open("rb") as handle:
        return _message(
            client.request(
                "POST",
                "/api/method/upload_file",
                command="file.upload",
                data=data,
                files={"file": (source.name, handle)},
            )
        )


def delete_file(client: ApiClient, file_name: str) -> Any:
    return delete_doc(client, "File", file_name)
