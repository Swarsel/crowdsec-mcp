from __future__ import annotations

import os
import time
from typing import Any

import httpx


class LAPIError(RuntimeError):
    pass


class CrowdSecClient:
    def __init__(
        self,
        base_url: str | None = None,
        bouncer_key: str | None = None,
        machine_id: str | None = None,
        machine_password: str | None = None,
        verify_tls: bool | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.base_url = (
            base_url or os.environ.get("CROWDSEC_LAPI_URL", "http://localhost:8080")
        ).rstrip("/")
        self.bouncer_key = bouncer_key or os.environ.get("CROWDSEC_BOUNCER_KEY")
        self.machine_id = machine_id or os.environ.get("CROWDSEC_MACHINE_ID")
        self.machine_password = machine_password or os.environ.get(
            "CROWDSEC_MACHINE_PASSWORD"
        )
        if verify_tls is None:
            verify_tls = (
                os.environ.get("CROWDSEC_VERIFY_TLS", "true").lower() != "false"
            )
        self._client = httpx.Client(
            base_url=self.base_url, timeout=timeout, verify=verify_tls
        )
        self._jwt: str | None = None
        self._jwt_expiry: float = 0.0

    @property
    def alerts_available(self) -> bool:
        return bool(self.machine_id and self.machine_password)

    def _login(self) -> str:
        if not self.alerts_available:
            raise LAPIError(
                "Alert queries require machine credentials. Set CROWDSEC_MACHINE_ID and "
                "CROWDSEC_MACHINE_PASSWORD (register with `cscli machines add`)."
            )
        resp = self._client.post(
            "/v1/watchers/login",
            json={"machine_id": self.machine_id, "password": self.machine_password},
        )
        if resp.status_code != 200:
            raise LAPIError(
                f"LAPI machine login failed ({resp.status_code}): {resp.text}"
            )
        data = resp.json()
        self._jwt = data["token"]
        # Refresh a minute before the server-side expiry to avoid races.
        self._jwt_expiry = time.monotonic() + 3300
        return self._jwt

    def _jwt_header(self) -> dict[str, str]:
        if self._jwt is None or time.monotonic() >= self._jwt_expiry:
            self._login()
        return {"Authorization": f"Bearer {self._jwt}"}

    def _bouncer_header(self) -> dict[str, str]:
        if not self.bouncer_key:
            raise LAPIError(
                "Decision queries require a bouncer API key. Set CROWDSEC_BOUNCER_KEY "
                "(register with `cscli bouncers add`)."
            )
        return {"X-Api-Key": self.bouncer_key}

    @staticmethod
    def _clean(params: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in params.items() if v is not None}

    def get_decisions(self, **params: Any) -> list[dict[str, Any]]:
        resp = self._client.get(
            "/v1/decisions", headers=self._bouncer_header(), params=self._clean(params)
        )
        if resp.status_code != 200:
            raise LAPIError(
                f"GET /v1/decisions failed ({resp.status_code}): {resp.text}"
            )
        return resp.json() or []

    def get_decisions_stream(self, **params: Any) -> dict[str, Any]:
        resp = self._client.get(
            "/v1/decisions/stream",
            headers=self._bouncer_header(),
            params=self._clean(params),
        )
        if resp.status_code != 200:
            raise LAPIError(
                f"GET /v1/decisions/stream failed ({resp.status_code}): {resp.text}"
            )
        return resp.json() or {"new": [], "deleted": []}

    def get_alerts(self, **params: Any) -> list[dict[str, Any]]:
        resp = self._client.get(
            "/v1/alerts", headers=self._jwt_header(), params=self._clean(params)
        )
        if resp.status_code != 200:
            raise LAPIError(f"GET /v1/alerts failed ({resp.status_code}): {resp.text}")
        return resp.json() or []

    def get_alert(self, alert_id: str) -> dict[str, Any]:
        resp = self._client.get(f"/v1/alerts/{alert_id}", headers=self._jwt_header())
        if resp.status_code != 200:
            raise LAPIError(
                f"GET /v1/alerts/{alert_id} failed ({resp.status_code}): {resp.text}"
            )
        return resp.json()
