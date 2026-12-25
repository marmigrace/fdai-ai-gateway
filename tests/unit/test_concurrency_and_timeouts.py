"""Quota under concurrent calls, and the per-call backend timeout (issue 28)."""

import asyncio
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from fdai_gateway.app import create_app
from fdai_gateway.config import parse_policy
from fdai_gateway.pipeline import Gateway, GatewayRequest, QuotaLedger
from fdai_gateway.provider import MockProvider

FULL = "fake-token-full"
TIMEOUT = 0.25


class SlowReadDict(dict):
    """Yields to other threads between the read and the write, so a missing lock always shows."""

    def get(self, key, default=None):
        value = super().get(key, default)
        time.sleep(0.002)
        return value


class HangingProvider(MockProvider):
    """Backends named in `hang` block until `release` is set. The rest answer at once."""

    def __init__(self, hang: set[str]) -> None:
        super().__init__()
        self.hang = hang
        self.release = threading.Event()
        self.entered = threading.Event()

    def call(self, backend, model, text):
        if backend in self.hang:
            self.calls.append((backend, model))
            self.entered.set()
            self.release.wait(30)
            raise RuntimeError("SECRET-LATE-ERROR")
        return super().call(backend, model, text)


@pytest.fixture
def hanging():
    made: list[HangingProvider] = []

    def make(*hang: str) -> HangingProvider:
        made.append(HangingProvider(set(hang)))
        return made[-1]

    yield make
    for provider in made:
        provider.release.set()


@pytest.fixture
def short_policy(raw_policy):
    raw_policy["backend_timeout_seconds"] = TIMEOUT
    return parse_policy(raw_policy)


def req(text="hello") -> GatewayRequest:
    return GatewayRequest("responses", "chat-small", text, FULL)


def test_concurrent_reservations_never_exceed_the_quota(policy):
    app = policy.applications["app-tiny"]  # quota 30
    ledger = QuotaLedger()
    ledger._used = SlowReadDict()
    with ThreadPoolExecutor(16) as pool:
        granted = sum(pool.map(lambda _: ledger.try_reserve(app, 10), range(16)))
    assert granted == 3
    assert ledger.used("app-tiny") == 30


def test_hung_backend_times_out_and_falls_back(short_policy, sink, hanging):
    provider = hanging("mock-a")
    r = Gateway(short_policy, provider, sink).handle(req())
    assert (r.status, r.outcome) == (200, "ok")
    assert [b for b, _ in provider.calls] == ["mock-a", "mock-b"]
    event = sink.events[0]
    assert (event.backend, event.attempts, event.timeouts) == ("mock-b", 2, 1)


def test_all_backends_hung_is_503_within_a_bounded_time(short_policy, sink, hanging):
    provider = hanging("mock-a", "mock-b")
    start = time.monotonic()
    r = Gateway(short_policy, provider, sink).handle(req("SECRET-PROMPT"))
    elapsed = time.monotonic() - start
    assert (r.status, r.outcome) == (503, "backend_unavailable")
    assert len(provider.calls) == short_policy.max_attempts == 2
    assert TIMEOUT * 2 <= elapsed < 5  # far below the 30 s the backends would hang for
    assert (sink.events[0].attempts, sink.events[0].timeouts) == (2, 2)
    assert "SECRET" not in repr(sink.events) + repr(r.body)


def test_timed_out_call_keeps_its_quota_reservation(short_policy, sink, hanging):
    gw = Gateway(short_policy, hanging("mock-a", "mock-b"), sink)
    gw.handle(req())
    assert gw.ledger.used("app-full") == sink.events[0].tokens > 0


def test_late_answer_after_a_timeout_changes_nothing(short_policy, sink, hanging):
    provider = hanging("mock-a")
    gw = Gateway(short_policy, provider, sink)
    r = gw.handle(req())
    used = gw.ledger.used("app-full")
    provider.release.set()
    time.sleep(0.05)
    assert r.status == 200
    assert len(sink.events) == 1 and gw.ledger.used("app-full") == used


def test_timeout_error_raised_by_a_provider_is_not_a_gateway_timeout(short_policy, sink):
    class Boom:
        def call(self, backend, model, text):
            raise TimeoutError("SECRET")

    r = Gateway(short_policy, Boom(), sink).handle(req())
    assert (r.status, r.outcome) == (502, "backend_error")
    assert (sink.events[0].attempts, sink.events[0].timeouts) == (1, 0)


def test_hung_backend_does_not_block_other_http_requests(raw_policy, sink, hanging):
    raw_policy["backend_timeout_seconds"] = 10
    provider = hanging("mock-a")
    app = create_app(parse_policy(raw_policy), provider, sink)

    async def scenario():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            slow = asyncio.create_task(
                client.post(
                    "/v1/responses",
                    json={"model": "chat-small", "input": "hi"},
                    headers={"Authorization": f"Bearer {FULL}"},
                )
            )
            while not provider.entered.is_set():
                await asyncio.sleep(0.01)
            health = await client.get("/health")
            still_waiting = not slow.done()
            provider.release.set()
            await slow
            return health.status_code, still_waiting

    assert asyncio.run(asyncio.wait_for(scenario(), 20)) == (200, True)
