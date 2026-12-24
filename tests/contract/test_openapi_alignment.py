"""The harness serves the paths and documented statuses of the published contract."""

from pathlib import Path

from fastapi.testclient import TestClient

from fdai_gateway.app import create_app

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
