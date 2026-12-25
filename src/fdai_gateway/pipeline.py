"""The policy sequence, in fixed order:

identity -> application/model authorisation -> size and quotas -> content safety
-> approved backend -> transient-only fallback -> telemetry.

A denial at any stage returns at once. Only backend transient errors reach fallback.
Quota values are samples, not production advice. The mock token check is not Entra.
"""

from __future__ import annotations

import hmac
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from .config import AppConfig, PolicyConfig
from .provider import Provider, ProviderError, call_with_timeout
from .telemetry import TelemetryEvent, TelemetrySink

OUTPUT_TOKEN_RESERVE = 8


@dataclass(frozen=True)
class GatewayRequest:
    capability: str  # "responses" or "embeddings"
    model: str
    text: str
    bearer: str | None


@dataclass(frozen=True)
class GatewayResponse:
    status: int
    outcome: str
    trace_id: str
    body: dict[str, object]


@dataclass
class _Ctx:
    app: AppConfig | None = None
    backend: str | None = None
    attempts: int = 0
    timeouts: int = 0
    tokens: int = 0


class QuotaLedger:
    """Per-application token counter, safe to use from several threads in one process.

    Reserved up front, not refunded on backend failure or timeout.
    """

    def __init__(self) -> None:
        self._used: dict[str, int] = {}
        self._lock = threading.Lock()

    def try_reserve(self, app: AppConfig, tokens: int) -> bool:
        with self._lock:  # check and update together, or two callers can both pass the check
            used = self._used.get(app.app_id, 0)
            if used + tokens > app.token_quota:
                return False
            self._used[app.app_id] = used + tokens
            return True

    def used(self, app_id: str) -> int:
        return self._used.get(app_id, 0)


def estimate_tokens(text: str) -> int:
    return len(text) // 4 + 1 + OUTPUT_TOKEN_RESERVE


class Gateway:
    def __init__(
        self,
        policy: PolicyConfig,
        provider: Provider,
        telemetry: TelemetrySink,
        clock: Callable[[], float] = time.monotonic,
        trace_ids: Callable[[], str] = lambda: uuid.uuid4().hex,
    ) -> None:
        self.policy = policy
        self.provider = provider
        self.telemetry = telemetry
        self.ledger = QuotaLedger()
        self._clock = clock
        self._trace_ids = trace_ids

    def authenticate(self, bearer: str | None) -> AppConfig | None:
        if not bearer:
            return None
        supplied = bearer.encode("utf-8")
        found: AppConfig | None = None
        for app in self.policy.applications.values():  # no early exit across apps
            if hmac.compare_digest(app.token.encode("utf-8"), supplied):
                found = app
        return found

    def refuse(
        self, capability: str, bearer: str | None, status: int, code: str
    ) -> GatewayResponse:
        """Refuse before the pipeline (bad or oversized body). Emits telemetry, echoes nothing."""
        start = self._clock()
        trace = self._trace_ids()
        app = self.authenticate(bearer)
        if app is None:
            status, code = 401, "unauthenticated"
        self.telemetry.emit(
            TelemetryEvent(
                trace_id=trace,
                app_id=app.app_id if app else None,
                capability=capability,
                model=None,
                outcome=code,
                status=status,
                backend=None,
                attempts=0,
                timeouts=0,
                tokens=0,
                latency_ms=(self._clock() - start) * 1000,
            )
        )
        return GatewayResponse(status, code, trace, {"error": {"code": code, "trace_id": trace}})

    def list_models(self, bearer: str | None) -> list[str] | None:
        app = self.authenticate(bearer)
        if app is None:
            return None
        return sorted(
            m.name
            for m in self.policy.models.values()
            if m.capability in app.capabilities and m.model_class in app.model_classes
        )

    def handle(self, req: GatewayRequest) -> GatewayResponse:
        start = self._clock()
        trace = self._trace_ids()
        ctx = _Ctx()

        def done(status: int, outcome: str, body: dict[str, object]) -> GatewayResponse:
            self.telemetry.emit(
                TelemetryEvent(
                    trace_id=trace,
                    app_id=ctx.app.app_id if ctx.app else None,
                    capability=req.capability,
                    model=req.model if req.model in self.policy.models else None,
                    outcome=outcome,
                    status=status,
                    backend=ctx.backend,
                    attempts=ctx.attempts,
                    timeouts=ctx.timeouts,
                    tokens=ctx.tokens,
                    latency_ms=(self._clock() - start) * 1000,
                )
            )
            return GatewayResponse(status, outcome, trace, body)

        def deny(status: int, code: str) -> GatewayResponse:
            return done(status, code, {"error": {"code": code, "trace_id": trace}})

        # 1. identity
        app = self.authenticate(req.bearer)
        if app is None:
            return deny(401, "unauthenticated")
        ctx.app = app

        # 2. application and model authorisation
        model = self.policy.models.get(req.model)
        if (
            model is None
            or model.capability != req.capability
            or req.capability not in app.capabilities
            or model.model_class not in app.model_classes
        ):
            return deny(403, "forbidden")

        # 3. size, then quota
        if len(req.text) > self.policy.max_input_chars:
            return deny(413, "request_too_large")
        tokens = estimate_tokens(req.text)
        if not self.ledger.try_reserve(app, tokens):
            return deny(429, "quota_exceeded")
        ctx.tokens = tokens

        # 4. content safety
        lowered = req.text.lower()
        if any(term in lowered for term in self.policy.blocked_terms):
            return deny(400, "content_blocked")

        # 5 and 6. approved backends, in order; fall over on transient errors only
        for backend in model.backends[: self.policy.max_attempts]:
            ctx.attempts += 1
            try:
                result = call_with_timeout(
                    self.provider,
                    backend,
                    model.name,
                    req.text,
                    self.policy.backend_timeout_seconds,
                )
            except ProviderError as err:
                ctx.timeouts += err.kind == "timeout"
                if err.transient:
                    continue
                return deny(502, "backend_error")
            except Exception:  # fail closed: no fallback, no exception text in the response
                return deny(502, "backend_error")
            ctx.backend = result.backend
            return done(
                200,
                "ok",
                {
                    "model": model.name,
                    "output": result.output,
                    "usage": {
                        "input_tokens": result.input_tokens,
                        "output_tokens": result.output_tokens,
                    },
                    "trace_id": trace,
                },
            )
        return deny(503, "backend_unavailable")
