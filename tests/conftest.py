import json
from pathlib import Path

import pytest

from fdai_gateway.config import PolicyConfig, load_policy
from fdai_gateway.pipeline import Gateway
from fdai_gateway.provider import MockProvider
from fdai_gateway.telemetry import TelemetrySink

FIXTURE = Path(__file__).parent / "fixtures" / "sample-policy.json"


@pytest.fixture
def raw_policy() -> dict:
    return json.loads(FIXTURE.read_text("utf-8"))


@pytest.fixture
def policy() -> PolicyConfig:
    return load_policy(FIXTURE)


@pytest.fixture
def provider() -> MockProvider:
    return MockProvider()


@pytest.fixture
def sink() -> TelemetrySink:
    return TelemetrySink()


@pytest.fixture
def gateway(policy: PolicyConfig, provider: MockProvider, sink: TelemetrySink) -> Gateway:
    ticks = iter(range(0, 10_000))
    return Gateway(
        policy, provider, sink, clock=lambda: next(ticks) / 1000, trace_ids=lambda: "trace-1"
    )
