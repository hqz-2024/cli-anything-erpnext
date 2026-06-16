from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class FrappeError(Exception):
    message: str
    error_type: str = "FrappeError"
    http_status: int | None = None
    suggestion: str | None = None

    def __str__(self) -> str:
        return self.message


def _message_from_server_messages(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        outer = json.loads(raw)
        if not outer:
            return None
        inner = json.loads(outer[0])
        message = inner.get("message")
        return str(message) if message else None
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def suggestion_for(error_type: str, message: str, command: str | None = None) -> str | None:
    lower = message.lower()
    if "required" in lower or error_type == "ValidationError":
        return "Run: cli-anything-erpnext doctype required <DocType> --json"
    if "permission" in lower or error_type in {"PermissionError", "AuthenticationError"}:
        return "Run: cli-anything-erpnext auth whoami --json and inspect roles or document permissions."
    if "does not exist" in lower:
        return "Run: cli-anything-erpnext doctype list --json or doc list <DocType> --json."
    if "record has changed" in lower or "deadlock" in lower:
        return "Retry the command; cli-anything-erpnext automatically retries transient lock conflicts."
    return None


def normalize_frappe_error(payload: dict[str, Any], http_status: int | None, command: str | None = None) -> FrappeError:
    error_type = str(payload.get("exc_type") or payload.get("exception") or "FrappeError")
    if "." in error_type:
        error_type = error_type.rsplit(".", 1)[-1].split(":", 1)[0]
    message = _message_from_server_messages(payload.get("_server_messages"))
    if not message:
        message = str(payload.get("message") or payload.get("exception") or "ERPNext request failed")
    return FrappeError(
        message=message,
        error_type=error_type,
        http_status=http_status,
        suggestion=suggestion_for(error_type, message, command),
    )
