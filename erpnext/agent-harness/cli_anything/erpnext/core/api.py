from __future__ import annotations

import json
import time
from typing import Any
from urllib.parse import quote, urljoin

import requests

from cli_anything.erpnext.core.config import Profile
from cli_anything.erpnext.core.errors import FrappeError, normalize_frappe_error


TRANSIENT_TYPES = {"QueryDeadlockError", "DeadlockError", "TimestampMismatchError"}
TRANSIENT_TEXT_MARKERS = (
    "deadlock",
    "lock wait timeout",
    "record has changed",
    "timestamp mismatch",
    "timestampmismatch",
    "transient lock conflict",
    "try restarting transaction",
)


class ApiClient:
    def __init__(
        self,
        base_url: str,
        profile: Profile | None = None,
        session: requests.Session | None = None,
        retry_attempts: int = 3,
        retry_sleep: float = 0.25,
        timeout: float | tuple[float, float] | None = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.session = session or requests.Session()
        self.retry_attempts = retry_attempts
        self.retry_sleep = retry_sleep
        self.timeout = timeout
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

    def _quote_segment(self, value: str) -> str:
        return quote(value, safe="")

    def _payload_from_response(self, response: requests.Response) -> Any:
        try:
            return response.json()
        except ValueError:
            headers = getattr(response, "headers", {}) or {}
            content_type = headers.get("content-type", "unknown")
            snippet = response.text.strip()[:120]
            message = f"ERPNext returned non-json response (HTTP {response.status_code}, content-type {content_type})"
            if snippet:
                message = f"{message}: {snippet}"
            raise FrappeError(message=message, error_type="ProtocolError", http_status=response.status_code)

    def _sync_response_cookies(self, response: requests.Response) -> None:
        cookies = getattr(response, "cookies", None)
        if cookies:
            self.session.cookies.update(cookies)

    def _network_error(self, exc: requests.RequestException) -> FrappeError:
        return FrappeError(
            message=f"ERPNext network request failed: {exc}",
            error_type="NetworkError",
            http_status=None,
            suggestion="Check the ERPNext URL and network connectivity, then retry.",
        )

    def _is_transient(self, error: FrappeError) -> bool:
        if error.error_type in TRANSIENT_TYPES:
            return True
        haystack = " ".join(
            part.lower()
            for part in (error.error_type, error.message, error.suggestion)
            if part
        )
        return any(marker in haystack for marker in TRANSIENT_TEXT_MARKERS)

    def request(self, method: str, path: str, command: str | None = None, **kwargs: Any) -> Any:
        params = kwargs.pop("params", None)
        if params:
            kwargs["params"] = self._json_params(params)
        if "timeout" not in kwargs and self.timeout is not None:
            kwargs["timeout"] = self.timeout
        last_error: FrappeError | None = None
        for attempt in range(self.retry_attempts):
            try:
                response = self.session.request(method, self._url(path), **kwargs)
            except requests.RequestException as exc:
                last_error = self._network_error(exc)
                if attempt + 1 < self.retry_attempts:
                    time.sleep(self.retry_sleep)
                    continue
                raise last_error
            self._sync_response_cookies(response)
            payload = self._payload_from_response(response)
            error_payload = payload if isinstance(payload, dict) else {"message": str(payload)}
            if 200 <= response.status_code < 300 and "exception" not in error_payload and "exc_type" not in error_payload:
                return payload
            last_error = normalize_frappe_error(error_payload, response.status_code, command)
            if self._is_transient(last_error) and attempt + 1 < self.retry_attempts:
                time.sleep(self.retry_sleep)
                continue
            raise last_error
        if last_error:
            raise last_error
        raise FrappeError("ERPNext request failed", http_status=None)

    def method(self, dotted_path: str, args: dict[str, Any] | None = None, http_method: str = "GET") -> Any:
        if http_method.upper() == "GET":
            return self.request("GET", f"/api/method/{dotted_path}", command=f"method.{dotted_path}", params=args)
        return self.request("POST", f"/api/method/{dotted_path}", command=f"method.{dotted_path}", json=args or {})

    def get_resource(self, doctype: str, name: str | None = None, params: dict[str, Any] | None = None) -> Any:
        quoted_doctype = self._quote_segment(doctype)
        suffix = f"/{self._quote_segment(name)}" if name else ""
        return self.request("GET", f"/api/resource/{quoted_doctype}{suffix}", command=f"resource.{doctype}", params=params)

    def post_resource(self, doctype: str, data: dict[str, Any]) -> Any:
        quoted_doctype = self._quote_segment(doctype)
        return self.request("POST", f"/api/resource/{quoted_doctype}", command=f"resource.{doctype}.create", json=data)
