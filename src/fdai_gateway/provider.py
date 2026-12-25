"""Provider interface, the per-call time limit and an offline, scripted mock."""

from __future__ import annotations

import threading
from concurrent.futures import Future, wait
from dataclasses import dataclass, field
from typing import Protocol

TRANSIENT_KINDS = frozenset({"timeout", "unavailable", "rate_limited"})


class ProviderError(Exception):
    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind

    @property
    def transient(self) -> bool:
        return self.kind in TRANSIENT_KINDS


@dataclass(frozen=True)
class ProviderResult:
    backend: str
    output: str
    input_tokens: int
    output_tokens: int


class Provider(Protocol):
    def call(self, backend: str, model: str, text: str) -> ProviderResult: ...


def call_with_timeout(
    provider: Provider, backend: str, model: str, text: str, seconds: float
) -> ProviderResult:
    """Stop waiting after `seconds` and raise a transient "timeout" error.

    Python cannot stop a running thread, so a hung call stays in its daemon thread until it
    returns. Its late answer or error is dropped.
    """
    future: Future[ProviderResult] = Future()

    def work() -> None:
        try:
            future.set_result(provider.call(backend, model, text))
        except BaseException as err:  # handed to the caller by future.result()
            future.set_exception(err)

    threading.Thread(target=work, name=f"backend-{backend}", daemon=True).start()
    if not wait([future], timeout=seconds).done:
        raise ProviderError("timeout")
    return future.result()


@dataclass
class MockProvider:
    """Replays a per-backend script: "ok", a transient kind, or "bad_request".

    Never used for real traffic. An exhausted script means "ok". `calls` records
    (backend, model) only, never content.
    """

    script: dict[str, list[str]] = field(default_factory=dict)
    calls: list[tuple[str, str]] = field(default_factory=list)

    def call(self, backend: str, model: str, text: str) -> ProviderResult:
        self.calls.append((backend, model))
        queue = self.script.get(backend, [])
        step = queue.pop(0) if queue else "ok"
        if step != "ok":
            raise ProviderError(step)
        return ProviderResult(backend, f"mock:{model}", len(text) // 4 + 1, 8)
