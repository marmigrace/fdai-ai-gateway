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
    c, _, _ = client(policy)
    assert c.post("/v1/responses", content=b"not json", headers=H).status_code == 400
    assert c.post("/v1/responses", json={"model": 5}, headers=H).status_code == 400
    assert c.post("/v1/responses", content=b"not json").status_code == 401
    assert c.post("/v1/responses", json={}, headers={"Authorization": "Basic x"}).status_code == 401
