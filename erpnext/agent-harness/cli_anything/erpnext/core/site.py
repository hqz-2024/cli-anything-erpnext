from __future__ import annotations

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.auth import whoami


def ping(client: ApiClient) -> dict:
    return client.method("ping")


def site_status(client: ApiClient) -> dict:
    ping_result = ping(client)
    user = whoami(client)
    return {"reachable": True, "ping": ping_result.get("message"), "user": user}


def versions(client: ApiClient) -> dict:
    return client.method("frappe.utils.change_log.get_versions")
