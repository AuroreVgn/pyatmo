"""Deterministic HTTP-dispatch benchmark for the rolling API budget."""

from collections import deque
from contextlib import asynccontextmanager

import pytest

from pyatmo.auth import AbstractAsyncAuth
from pyatmo.const import SETTHERMMODE_ENDPOINT
from pyatmo.exceptions import LocalRateLimitError

from .common import MockResponse


class BenchmarkAuth(AbstractAsyncAuth):
    """Use a synthetic token, never real credentials."""

    async def async_get_access_token(self) -> str:
        return "benchmark"


class Transport:
    """Count actual transport invocations without network access."""

    def __init__(self):
        self.calls = []

    @asynccontextmanager
    async def post(self, url, **_kwargs):
        self.calls.append(url)
        yield MockResponse({"status": "ok"}, 200)


@pytest.mark.parametrize("limited", [False, True])
async def test_daily_http_dispatch_budget(monkeypatch, limited):
    """Replay identical polling and command demand with and without a budget."""
    clock = 10000.0
    monkeypatch.setattr("pyatmo.auth.monotonic", lambda: clock)
    transport = Transport()
    auth = BenchmarkAuth(websession=transport)
    if not limited:
        auth.configure_request_budget(None)

    window = deque()
    peak = 0
    blocked = 0
    commands = 0
    for minute in range(24 * 60):
        clock = 10000.0 + minute * 60
        endpoints = ["api/homestatus", "api/homesdata"]
        if minute % 15 == 0:
            endpoints.insert(0, SETTHERMMODE_ENDPOINT)
        for endpoint in endpoints:
            try:
                await auth.async_post_api_request(endpoint=endpoint)
            except LocalRateLimitError:
                assert endpoint != SETTHERMMODE_ENDPOINT
                blocked += 1
            else:
                commands += endpoint == SETTHERMMODE_ENDPOINT
                window.append(clock)
                while window[0] <= clock - 3600:
                    window.popleft()
                peak = max(peak, len(window))

    total = len(transport.calls)
    assert commands == 96
    assert total + blocked == 2976
    assert auth.request_statistics()["total_requests"] == total
    if limited:
        assert peak <= 90
        assert total <= 24 * 90
        assert blocked > 0
    else:
        assert total == 2976
        assert peak == 124
        assert blocked == 0
    print(  # noqa: T201 - benchmark output for CI
        f"limited={limited} HTTP={total} blocked={blocked} "
        f"commands={commands} peak_hour={peak}"
    )
