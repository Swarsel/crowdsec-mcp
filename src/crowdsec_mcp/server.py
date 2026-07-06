from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from crowdsec_mcp.client import CrowdSecClient

mcp = FastMCP("crowdsec")
_client: CrowdSecClient | None = None


def client() -> CrowdSecClient:
    global _client
    if _client is None:
        _client = CrowdSecClient()
    return _client


@mcp.tool
def list_decisions(
    scope: str | None = None,
    value: str | None = None,
    type: str | None = None,
    ip: str | None = None,
    range: str | None = None,
    origins: str | None = None,
    scenarios_containing: str | None = None,
    scenarios_not_containing: str | None = None,
) -> list[dict[str, Any]]:
    return client().get_decisions(
        scope=scope,
        value=value,
        type=type,
        ip=ip,
        range=range,
        origins=origins,
        scenarios_containing=scenarios_containing,
        scenarios_not_containing=scenarios_not_containing,
    )


@mcp.tool
def decisions_stream(
    startup: bool = True,
    scopes: str | None = None,
    origins: str | None = None,
    scenarios_containing: str | None = None,
    scenarios_not_containing: str | None = None,
) -> dict[str, Any]:
    return client().get_decisions_stream(
        startup=startup,
        scopes=scopes,
        origins=origins,
        scenarios_containing=scenarios_containing,
        scenarios_not_containing=scenarios_not_containing,
    )


@mcp.tool
def list_alerts(
    scope: str | None = None,
    value: str | None = None,
    scenario: str | None = None,
    ip: str | None = None,
    range: str | None = None,
    since: str | None = None,
    until: str | None = None,
    has_active_decision: bool | None = None,
    decision_type: str | None = None,
    origin: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    return client().get_alerts(
        scope=scope,
        value=value,
        scenario=scenario,
        ip=ip,
        range=range,
        since=since,
        until=until,
        has_active_decision=has_active_decision,
        decision_type=decision_type,
        origin=origin,
        limit=limit,
    )


@mcp.tool
def get_alert(alert_id: str) -> dict[str, Any]:
    return client().get_alert(alert_id)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
