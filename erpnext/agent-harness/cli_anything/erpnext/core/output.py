from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core.errors import FrappeError


def success_envelope(
    command: str,
    data: Any,
    profile: str | None = None,
    url: str | None = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "ok": True,
        "command": command,
        "profile": profile,
        "url": url,
        "data": data,
        "meta": meta or {},
    }


def error_envelope(
    command: str,
    error: FrappeError,
    profile: str | None = None,
    url: str | None = None,
) -> dict[str, Any]:
    return {
        "ok": False,
        "command": command,
        "profile": profile,
        "url": url,
        "error": {
            "type": error.error_type,
            "http_status": error.http_status,
            "message": error.message,
            "suggestion": error.suggestion,
        },
    }
