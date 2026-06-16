from __future__ import annotations

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.config import Profile
from cli_anything.erpnext.core.errors import FrappeError


def login(client: ApiClient, profile: Profile, user: str, password: str) -> Profile:
    client.request("POST", "/api/method/login", command="auth.login", data={"usr": user, "pwd": password})
    profile.user = user
    profile.auth_type = "session"
    profile.cookies = dict(client.session.cookies)
    return profile


def logout(client: ApiClient) -> dict:
    return client.method("logout", http_method="POST")


def whoami(client: ApiClient) -> str:
    result = client.method("frappe.auth.get_logged_user")
    user = result.get("message") if isinstance(result, dict) else None
    if user is None:
        raise FrappeError(
            message="ERPNext whoami response missing message",
            error_type="ProtocolError",
            http_status=None,
        )
    return user
