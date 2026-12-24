"""The harness serves the paths and documented statuses of the published contract."""

import re
from pathlib import Path

from fastapi.testclient import TestClient

from fdai_gateway.app import create_app
from fdai_gateway.provider import MockProvider

OPENAPI = Path(__file__).parents[2] / "contracts" / "openapi.yaml"


def test_contract_paths_are_served(policy):
    text = OPENAPI.read_text("utf-8")
    routes = {r.path for r in create_app(policy).routes}
    for path in ("/v1/responses", "/v1/embeddings", "/v1/models", "/health"):
        assert path in text
        assert path in routes


def test_documented_error_statuses_are_produced(policy):
    c = TestClient(create_app(policy))
    body = {"model": "chat-small", "input": "hi"}
    assert c.post("/v1/responses", json=body).status_code == 401
    h = {"Authorization": "Bearer fake-token-chat"}
    assert (
        c.post("/v1/embeddings", json={**body, "model": "embed-small"}, headers=h).status_code
        == 403
    )
    tiny = {"Authorization": "Bearer fake-token-tiny"}
    codes = [c.post("/v1/responses", json=body, headers=tiny).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def _documented(path: str) -> set[str]:
    """Status codes listed for a path (flow-style YAML, one operation per line)."""
    lines = OPENAPI.read_text("utf-8").splitlines()
    block = lines[lines.index(f"  {path}:") + 1]
    return set(re.findall(r"'(\d{3})':", block))


def test_every_status_the_gateway_returns_is_documented(raw_policy):
    from fdai_gateway.config import parse_policy

    raw_policy["max_attempts"] = 2
    prov = MockProvider()
    c = TestClient(create_app(parse_policy(raw_policy), prov))
    full = {"Authorization": "Bearer fake-token-full"}
    chat = {"Authorization": "Bearer fake-token-chat"}
    tiny = {"Authorization": "Bearer fake-token-tiny"}
    seen: dict[str, set[str]] = {
        "/v1/responses": set(),
        "/v1/embeddings": set(),
        "/v1/models": set(),
    }

    def hit(path, body, headers):
        seen[path].add(str(c.post(path, json=body, headers=headers).status_code))

    r_ok = {"model": "chat-small", "input": "hi"}
    e_ok = {"model": "embed-small", "input": "hi"}
    for path, ok, bad_model in (
        ("/v1/responses", r_ok, "chat-restricted"),
        ("/v1/embeddings", e_ok, "chat-small"),
    ):
        hit(path, ok, full)  # 200
        hit(path, ok, None)  # 401
        hit(path, {**ok, "model": bad_model}, chat)  # 403
        hit(path, {**ok, "input": "x" * 201}, full)  # 413
        hit(path, {**ok, "input": "mock-unsafe-marker"}, full)  # 400
        hit(path, {"model": 5}, full)  # 400
        prov.script = {"mock-a": ["bad_request"]}
        hit(path, ok, full)  # 502
        prov.script = {"mock-a": ["timeout"], "mock-b": ["timeout"]}
        hit(path, ok, full)  # 503
    for _ in range(4):
        hit("/v1/responses", r_ok, tiny)  # 429 on the 4th
    seen["/v1/embeddings"].add(
        str(
            TestClient(create_app(parse_policy(raw_policy)))
            .post("/v1/embeddings", json=e_ok, headers=tiny)
            .status_code
        )
    )  # 403: tiny has no embeddings capability
    seen["/v1/models"].add(str(c.get("/v1/models").status_code))
    seen["/v1/models"].add(str(c.get("/v1/models", headers=full).status_code))
    for path, codes in seen.items():
        assert codes <= _documented(path), (path, codes - _documented(path))
    assert {"200", "400", "401", "403", "413", "502", "503"} <= seen["/v1/responses"]
    assert "429" in _documented("/v1/embeddings") and "429" in _documented("/v1/responses")
