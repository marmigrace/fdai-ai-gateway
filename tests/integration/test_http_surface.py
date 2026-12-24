from fastapi.testclient import TestClient

from fdai_gateway.app import create_app
from fdai_gateway.provider import MockProvider
from fdai_gateway.telemetry import TelemetrySink

H = {"Authorization": "Bearer fake-token-full"}


def client(policy, script=None):
    prov = MockProvider(script or {})
    sink = TelemetrySink()
    return TestClient(create_app(policy, prov, sink)), prov, sink


def test_health_needs_no_auth(policy):
    c, _, _ = client(policy)
    assert c.get("/health").json() == {"status": "ok"}


def test_responses_ok(policy):
    c, _, sink = client(policy)
    r = c.post("/v1/responses", json={"model": "chat-small", "input": "hi"}, headers=H)
    assert r.status_code == 200
    assert r.json()["output"] == "mock:chat-small"
    assert sink.events[0].outcome == "ok"


def test_embeddings_ok_with_list_input(policy):
    c, _, _ = client(policy)
    r = c.post("/v1/embeddings", json={"model": "embed-small", "input": ["a", "b"]}, headers=H)
    assert r.status_code == 200


def test_http_fallback_on_transient_only(policy):
    c, prov, _ = client(policy, {"mock-a": ["timeout"]})
    assert (
        c.post("/v1/responses", json={"model": "chat-small", "input": "hi"}, headers=H).status_code
        == 200
    )
    assert [b for b, _ in prov.calls] == ["mock-a", "mock-b"]
    c, prov, _ = client(policy, {"mock-a": ["bad_request"]})
    assert (
        c.post("/v1/responses", json={"model": "chat-small", "input": "hi"}, headers=H).status_code
        == 502
    )
    assert [b for b, _ in prov.calls] == ["mock-a"]


def test_safety_block_over_http_no_backend(policy):
    c, prov, _ = client(policy)
    r = c.post(
        "/v1/responses", json={"model": "chat-small", "input": "mock-unsafe-marker"}, headers=H
    )
    assert r.status_code == 400
    assert prov.calls == []


def test_models_lists_only_authorised(policy):
    c, _, _ = client(policy)
    r = c.get("/v1/models", headers={"Authorization": "Bearer fake-token-chat"})
    assert [m["id"] for m in r.json()["data"]] == ["chat-small"]
    assert c.get("/v1/models").status_code == 401


def test_malformed_body_is_400_when_authenticated_401_otherwise(policy):
    c, _, sink = client(policy)
    assert c.post("/v1/responses", content=b"not json", headers=H).status_code == 400
    assert c.post("/v1/responses", json={"model": 5}, headers=H).status_code == 400
    assert c.post("/v1/responses", content=b"not json").status_code == 401
    assert c.post("/v1/responses", json={}, headers={"Authorization": "Basic x"}).status_code == 401
    assert [e.status for e in sink.events] == [400, 400, 401, 401]


def test_invalid_body_emits_telemetry_without_echo(policy):
    c, prov, sink = client(policy)
    r = c.post("/v1/responses", content=b"SECRET-BODY{{", headers=H)
    assert r.status_code == 400
    assert "SECRET" not in r.text
    (event,) = sink.events
    assert (event.app_id, event.outcome, event.status) == ("app-full", "invalid_request", 400)
    assert prov.calls == []


def test_deeply_nested_body_unauthenticated_is_401_no_crash(policy):
    c, _, sink = client(policy)
    r = c.post("/v1/responses", content=b"[" * 100000)
    assert r.status_code == 401
    assert [e.status for e in sink.events] == [401]


def test_deeply_nested_body_authenticated_is_rejected_not_500(policy):
    c, _, sink = client(policy)
    r = c.post("/v1/responses", content=b"[" * 100000, headers=H)
    assert r.status_code == 413
    assert sink.events[0].status == 413


def test_recursion_error_under_size_limit_is_400(raw_policy):
    from fdai_gateway.config import parse_policy

    raw_policy["max_input_chars"] = 5000  # body limit 34096 bytes
    c, _, sink = client(parse_policy(raw_policy))
    r = c.post("/v1/responses", content=b"[" * 30000, headers=H)
    assert r.status_code == 400
    assert sink.events[0].outcome == "invalid_request"


def test_streamed_body_over_limit_is_413_without_full_parse(policy, monkeypatch):
    parsed = []
    monkeypatch.setattr("fdai_gateway.app.json.loads", lambda b: parsed.append(b))

    def chunks():  # no Content-Length: chunked stream, limit is 200*6+4096 = 5296 bytes
        for _ in range(100):
            yield b"x" * 1000

    c, prov, sink = client(policy)
    r = c.post("/v1/responses", content=chunks(), headers=H)
    assert r.status_code == 413
    assert parsed == [] and prov.calls == []
    assert (sink.events[0].status, sink.events[0].app_id) == (413, "app-full")


def test_unexpected_provider_exception_over_http(policy):
    class Boom:
        def call(self, backend, model, text):
            raise RuntimeError("SECRET-EXC")

    sink = TelemetrySink()
    c = TestClient(create_app(policy, Boom(), sink))
    r = c.post("/v1/responses", json={"model": "chat-small", "input": "hi"}, headers=H)
    assert r.status_code == 502 and "SECRET" not in r.text
    assert sink.events[0].status == 502


def test_identity_is_checked_before_the_body_is_read(policy, monkeypatch):
    from starlette.requests import Request

    reads = []
    original = Request.stream

    async def spy(self):
        reads.append(1)
        async for chunk in original(self):
            yield chunk

    monkeypatch.setattr(Request, "stream", spy)
    c, _, _ = client(policy)
    r = c.post("/v1/responses", json={"model": "chat-small", "input": "hi"})
    assert r.status_code == 401
    assert reads == []
    # control: an authenticated request does read the body
    c.post("/v1/responses", json={"model": "chat-small", "input": "hi"}, headers=H)
    assert reads == [1]


def test_models_bad_token_is_401_with_telemetry(policy):
    c, _, sink = client(policy)
    assert c.get("/v1/models", headers={"Authorization": "Bearer nope"}).status_code == 401
    (event,) = sink.events
    assert (event.capability, event.outcome, event.status, event.app_id) == (
        "models",
        "unauthenticated",
        401,
        None,
    )
