from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.api import ApiClient


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def call_method(
    client: ApiClient,
    dotted_path: str,
    args: dict[str, Any] | None = None,
    http_method: str = "GET",
) -> Any:
    return _message(client.method(dotted_path, args or {}, http_method=http_method.upper()))


def describe_method(dotted_path: str) -> dict[str, Any]:
    return {
        "method": dotted_path,
        "call_command": f"cli-anything-erpnext --json method call {dotted_path}",
        "args": "Pass a JSON object with --args.",
        "http_methods": ["GET", "POST"],
    }
