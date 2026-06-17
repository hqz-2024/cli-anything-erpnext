from __future__ import annotations

from pathlib import Path
from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import list_docs


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def _html_response(message: Any) -> Any:
    if not isinstance(message, dict):
        return message
    html = message.get("html")
    style = message.get("style")
    if html is None and style is None:
        return message
    body = "" if html is None else str(html)
    if style:
        return f"<style>{style}</style>\n{body}"
    return body


def print_formats(client: ApiClient, doctype: str) -> list[dict[str, Any]]:
    return list_docs(
        client,
        "Print Format",
        fields=["name", "doc_type", "disabled", "standard"],
        filters={"doc_type": doctype, "disabled": 0},
        limit=200,
        order_by="name asc",
    )


def print_html(
    client: ApiClient,
    doctype: str,
    name: str,
    print_format: str | None = None,
) -> Any:
    return _html_response(
        _message(
            client.method(
                "frappe.www.printview.get_html_and_style",
                {"doc": doctype, "name": name, "print_format": print_format or "Standard"},
            )
        )
    )


def write_output(path: str | Path, content: str | bytes) -> str:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        output.write_bytes(content)
    else:
        output.write_text(content, encoding="utf-8")
    return str(output)
