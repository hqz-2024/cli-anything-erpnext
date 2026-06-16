from __future__ import annotations

import json
import time
from typing import Any
from urllib.parse import urljoin

import requests

from cli_anything.erpnext.core.config import Profile
from cli_anything.erpnext.core.errors import FrappeError, normalize_frappe_error


TRANSIENT_TYPES = {"QueryDeadlockError", "DeadlockError", "TimestampMismatchError"}


class ApiClient:
    def __init__(
        self,
        base_url: str,
        profile: Profile | None = None,
        session: requests.Session | None = None,
        retry_attempts: int = 3,
        retry_sleep: float = 0.25,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.session = session or requests.Session()
        self.retry_attempts = retry_attempts
        self.retry_sleep = retry_sleep
        if profile:
            self.apply_profile(profile)

    def apply_profile(self, profile: Profile) -> None:
        if profile.auth_type == "token" and profile.api_key and profile.api_secret:
            self.session.headers.update({"Authorization": f"token {profile.api_key}:{profile.api_secret}"})
        if profile.cookies:
            self.session.cookies.update(profile.cookies)

    def _url(self, path: str) -> str:
        return urljoin(self.base_url, path.lstrip("/"))

    def _json_params(self, params: dict[str, Any] | None) -> dict[str, Any]:
        encoded: dict[str, Any] = {}
        for key, value in (params or {}).items():
            if isinstance(value, (dict, list)):
                encoded[key] = json.dumps(value, separators=(",", ":"))
            elif value is not None:
                encoded[key] = value
        return encoded

    def _payload_from_response(self, response: requests.Response) -> Any:
        try:
            return response.json()
        except ValueError:
            return {"message": response.text}

    def _sync_response_cookies(self, response: requests.Response) -> None:
        cookies = getattr(response, "cookies", None)
        if cookies:
            self.session.cookies.update(cookies)

    def request(self, method: str, path: str, command: str | None = None, **kwargs: Any) -> Any:
        params = kwargs.pop("params", None)
        if params:
            kwargs["params"] = self._json_params(params)
        last_error: FrappeError | None = None
        for attempt in range(self.retry_attempts):
            response = self.session.request(method, self._url(path), **kwargs)
            self._sync_response_cookies(response)
            payload = self._payload_from_response(response)
            error_payload = payload if isinstance(payload, dict) else {"message": str(payload)}
            if 200 <= response.status_code < 300 and "exception" not in error_payload and "exc_type" not in error_payload:
                return payload
            last_error = normalize_frappe_error(error_payload, response.status_code, command)
            if last_error.error_type in TRANSIENT_TYPES and attempt + 1 < self.retry_attempts:
                time.sleep(self.retry_sleep)
                continue
            raise last_error
        if last_error:
            raise last_error
        raise FrappeError("ERPNext request failed", http_status=None)

    def method(self, dotted_path: str, args: dict[str, Any] | None = None, http_method: str = "GET") -> Any:
        if http_method.upper() == "GET":
            return self.request("GET", f"/api/method/{dotted_path}", command=f"method.{dotted_path}", params=args)
        return self.request("POST", f"/api/method/{dotted_path}", command=f"method.{dotted_path}", data=args or {})

    def get_resource(self, doctype: str, name: str | None = None, params: dict[str, Any] | None = None) -> Any:
        suffix = f"/{name}" if name else ""
        return self.request("GET", f"/api/resource/{doctype}{suffix}", command=f"resource.{doctype}", params=params)

    def post_resource(self, doctype: str, data: dict[str, Any]) -> Any:
        return self.request("POST", f"/api/resource/{doctype}", command=f"resource.{doctype}.create", json=data)
