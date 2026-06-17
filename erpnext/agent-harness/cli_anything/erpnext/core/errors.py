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


def _message_from_server_message(value: Any) -> str | None:
    if isinstance(value, dict):
        message = value.get("message")
        return str(message) if message else None
    if isinstance(value, list):
        for entry in value:
            message = _message_from_server_message(entry)
            if message:
                return message
        return None
    if isinstance(value, str):
        if not value.strip():
            return None
        try:
            decoded = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return value
        return _message_from_server_message(decoded)
    return None


def _message_from_server_messages(raw: Any) -> str | None:
    return _message_from_server_message(raw)


def _normalize_error_type(raw: Any) -> str:
    error_type = str(raw or "FrappeError")
    return error_type.rsplit(".", 1)[-1].split(":", 1)[0] or "FrappeError"


def suggestion_for(error_type: str, message: str, command: str | None = None) -> str | None:
    lower = message.lower()
    if "required" in lower or error_type == "ValidationError":
        return "Run: cli-anything-erpnext --json doctype required <DocType>"
    if "permission" in lower or error_type in {"PermissionError", "AuthenticationError"}:
        return "Run: cli-anything-erpnext --json site status and inspect profile, credentials, or document permissions."
    if "does not exist" in lower:
        return "Run: cli-anything-erpnext --json doctype list or cli-anything-erpnext --json doc list <DocType>."
    if "record has changed" in lower or "deadlock" in lower:
        return "Retry the command after a short pause; this looks like a transient lock conflict."
    return None


def normalize_frappe_error(payload: dict[str, Any], http_status: int | None, command: str | None = None) -> FrappeError:
    error_type = _normalize_error_type(payload.get("exc_type") or payload.get("exception"))
    message = _message_from_server_messages(payload.get("_server_messages"))
    if not message:
        message = str(payload.get("message") or payload.get("exception") or "ERPNext request failed")
    return FrappeError(
        message=message,
        error_type=error_type,
        http_status=http_status,
        suggestion=suggestion_for(error_type, message, command),
    )
