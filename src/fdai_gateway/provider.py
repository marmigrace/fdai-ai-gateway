"""Mock provider. Offline and scripted. Never used for real traffic."""

from __future__ import annotations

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


@dataclass
class MockProvider:
    """Replays a per-backend script: "ok", a transient kind, or "bad_request".

    An exhausted script means "ok". `calls` records (backend, model) only, never content.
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
