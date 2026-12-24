from fdai_gateway.pipeline import Gateway, GatewayRequest
from fdai_gateway.provider import MockProvider
from fdai_gateway.telemetry import TelemetrySink

FULL = "fake-token-full"
CHAT = "fake-token-chat"
TINY = "fake-token-tiny"


def req(text="hello", model="chat-small", bearer=FULL, capability="responses"):
    return GatewayRequest(capability, model, text, bearer)


# stage 1: identity
def test_missing_token_is_401(gateway: Gateway, provider: MockProvider):
    r = gateway.handle(req(bearer=None))
    assert (r.status, r.outcome) == (401, "unauthenticated")
    assert provider.calls == []


def test_unknown_and_empty_tokens_are_401(gateway: Gateway):
    assert gateway.handle(req(bearer="nope")).status == 401
    assert gateway.handle(req(bearer="")).status == 401


# stage 2: authorisation
def test_capability_not_granted_is_403(gateway: Gateway, provider: MockProvider):
    r = gateway.handle(req(model="embed-small", capability="embeddings", bearer=CHAT))
    assert (r.status, r.outcome) == (403, "forbidden")
    assert provider.calls == []


def test_model_class_not_granted_is_403(gateway: Gateway, provider: MockProvider):
    r = gateway.handle(req(model="chat-restricted", bearer=CHAT))
    assert r.status == 403
    assert provider.calls == []


def test_unknown_model_is_403_not_404(gateway: Gateway):
    assert gateway.handle(req(model="no-such-model")).status == 403


def test_model_used_on_wrong_capability_is_403(gateway: Gateway):
    assert gateway.handle(req(model="embed-small", capability="responses")).status == 403


def test_authorised_call_succeeds(gateway: Gateway):
    r = gateway.handle(req(model="chat-restricted"))
    assert (r.status, r.outcome) == (200, "ok")
    assert r.body["output"] == "mock:chat-restricted"


def test_authorisation_precedes_quota_and_safety(gateway: Gateway):
    r = gateway.handle(req(text="mock-unsafe-marker " * 50, model="chat-restricted", bearer=CHAT))
    assert r.status == 403
    assert gateway.ledger.used("app-chat") == 0


# stage 3: size and quota
def test_oversize_is_413_and_not_charged(gateway: Gateway, provider: MockProvider):
    r = gateway.handle(req(text="x" * 201))
    assert (r.status, r.outcome) == (413, "request_too_large")
    assert gateway.ledger.used("app-full") == 0
    assert provider.calls == []


def test_size_boundary_is_allowed(gateway: Gateway):
    assert gateway.handle(req(text="x" * 200)).status == 200


def test_quota_exhaustion_is_429_without_backend_call(gateway: Gateway, provider: MockProvider):
    for _ in range(3):  # 3 x 10 estimated tokens = quota of 30
        assert gateway.handle(req(bearer=TINY)).status == 200
    calls_before = len(provider.calls)
    r = gateway.handle(req(bearer=TINY))
    assert (r.status, r.outcome) == (429, "quota_exceeded")
    assert len(provider.calls) == calls_before


def test_quota_is_per_application(gateway: Gateway):
    for _ in range(4):
        gateway.handle(req(bearer=TINY))
    assert gateway.handle(req(bearer=FULL)).status == 200


# stage 4: content safety
def test_blocked_term_is_400_without_backend_call(gateway: Gateway, provider: MockProvider):
    r = gateway.handle(req(text="please MOCK-UNSAFE-MARKER now"))
    assert (r.status, r.outcome) == (400, "content_blocked")
    assert provider.calls == []


# stage 5 and 6: backend and fallback
def test_primary_backend_serves_when_healthy(gateway: Gateway, provider: MockProvider):
    r = gateway.handle(req())
    assert r.status == 200
    assert provider.calls == [("mock-a", "chat-small")]


def test_transient_error_falls_back_to_next_backend(provider: MockProvider, gateway: Gateway):
    for kind in ("timeout", "unavailable", "rate_limited"):
        provider.script = {"mock-a": [kind]}
        provider.calls.clear()
        r = gateway.handle(req())
        assert r.status == 200, kind
        assert [c[0] for c in provider.calls] == ["mock-a", "mock-b"]


def test_all_backends_transient_is_503(provider: MockProvider, gateway: Gateway):
    provider.script = {"mock-a": ["timeout"], "mock-b": ["unavailable"]}
    r = gateway.handle(req())
    assert (r.status, r.outcome) == (503, "backend_unavailable")
    assert len(provider.calls) == 2


def test_permanent_backend_error_does_not_fall_back(provider: MockProvider, gateway: Gateway):
    provider.script = {"mock-a": ["bad_request"]}
    r = gateway.handle(req())
    assert (r.status, r.outcome) == (502, "backend_error")
    assert provider.calls == [("mock-a", "chat-small")]


def test_fallback_is_bounded_by_max_attempts(raw_policy: dict, sink: TelemetrySink):
    from fdai_gateway.config import parse_policy

    raw_policy["max_attempts"] = 1
    p = MockProvider({"mock-a": ["timeout"]})
    gw = Gateway(parse_policy(raw_policy), p, sink)
    assert gw.handle(req()).status == 503
    assert p.calls == [("mock-a", "chat-small")]


def test_policy_denials_never_reach_any_backend(provider: MockProvider, gateway: Gateway):
    provider.script = {"mock-a": ["timeout"], "mock-b": ["timeout"]}
    gateway.handle(req(bearer=None))
    gateway.handle(req(model="chat-restricted", bearer=CHAT))
    gateway.handle(req(text="x" * 201))
    gateway.handle(req(text="mock-unsafe-marker"))
    for _ in range(4):
        gateway.handle(req(bearer=TINY))
    # only the 3 allowed calls reached a backend: first fails over a->b, others hit a
    assert provider.calls == [
        ("mock-a", "chat-small"),
        ("mock-b", "chat-small"),
        ("mock-a", "chat-small"),
        ("mock-a", "chat-small"),
    ]


def test_embeddings_follow_same_pipeline(gateway: Gateway):
    r = gateway.handle(req(model="embed-small", capability="embeddings"))
    assert r.status == 200


# telemetry
def test_telemetry_has_metadata_and_no_content(gateway: Gateway, sink: TelemetrySink):
    secret = "SECRET-PROMPT-TEXT"
    gateway.handle(req(text=secret))
    gateway.handle(req(text=secret, bearer="fake-token-bad"))
    assert len(sink.events) == 2
    ok, denied = sink.events
    assert (ok.app_id, ok.outcome, ok.status, ok.backend, ok.attempts) == (
        "app-full",
        "ok",
        200,
        "mock-a",
        1,
    )
    assert ok.trace_id == "trace-1" and ok.tokens > 0 and ok.latency_ms > 0
    assert (denied.app_id, denied.outcome, denied.backend) == (None, "unauthenticated", None)
    dump = repr(sink.events)
    assert secret not in dump and "fake-token" not in dump


def test_every_outcome_emits_exactly_one_event(gateway: Gateway, sink: TelemetrySink):
    gateway.handle(req(bearer=None))
    gateway.handle(req(model="chat-restricted", bearer=CHAT))
    gateway.handle(req(text="x" * 201))
    gateway.handle(req(text="mock-unsafe-marker"))
    gateway.handle(req())
    assert [e.status for e in sink.events] == [401, 403, 413, 400, 200]


def test_fallback_telemetry_records_attempts(provider: MockProvider, gateway: Gateway, sink):
    provider.script = {"mock-a": ["timeout"]}
    gateway.handle(req())
    assert (sink.events[0].attempts, sink.events[0].backend) == (2, "mock-b")


def test_list_models_only_authorised(gateway: Gateway):
    assert gateway.list_models(CHAT) == ["chat-small"]
    assert gateway.list_models(None) is None


# order: quota precedes content safety (swapping the stages must fail these)
def test_quota_is_checked_before_content_safety(gateway: Gateway):
    for _ in range(3):
        assert gateway.handle(req(bearer=TINY)).status == 200
    r = gateway.handle(req(text="mock-unsafe-marker", bearer=TINY))
    assert (r.status, r.outcome) == (429, "quota_exceeded")


def test_blocked_request_still_consumes_reserved_quota(gateway: Gateway):
    gateway.handle(req(text="mock-unsafe-marker", bearer=TINY))
    assert gateway.ledger.used("app-tiny") > 0


def test_unexpected_provider_exception_is_502_with_telemetry(gateway: Gateway, sink, provider):
    class Boom:
        def call(self, backend, model, text):
            raise RuntimeError("SECRET-EXC-TEXT")

    gateway.provider = Boom()
    r = gateway.handle(req(text="SECRET-PROMPT"))
    assert (r.status, r.outcome) == (502, "backend_error")
    assert "SECRET" not in repr(r.body)
    assert [(e.status, e.attempts) for e in sink.events] == [(502, 1)]
    assert "SECRET" not in repr(sink.events)


def test_token_comparison_is_constant_time_style(gateway: Gateway):
    assert gateway.authenticate("fake-token-full").app_id == "app-full"
    assert gateway.authenticate("fake-token-ful") is None
    assert gateway.authenticate("fake-token-fullx") is None
    assert gateway.authenticate("fake-tökən") is None
