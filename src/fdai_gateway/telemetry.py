"""Telemetry events. Metadata only: no prompt, completion or credential text."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TelemetryEvent:
    trace_id: str
    app_id: str | None
    capability: str
    model: str | None
    outcome: str
    status: int
    backend: str | None
    attempts: int
    timeouts: int
    tokens: int
    latency_ms: float


@dataclass
class TelemetrySink:
    events: list[TelemetryEvent] = field(default_factory=list)

    def emit(self, event: TelemetryEvent) -> None:
        self.events.append(event)
