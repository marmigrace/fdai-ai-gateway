"""FastAPI surface over the pipeline. Local use only; the provider is a mock."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse

from .config import PolicyConfig, load_policy
from .pipeline import Gateway, GatewayRequest
from .provider import MockProvider, Provider
from .telemetry import TelemetrySink


def _bearer(authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip() or None
    return None


def _text(payload: Any) -> str | None:
    value = payload.get("input") if isinstance(payload, dict) else None
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return "\n".join(value)
    return None


def create_app(
    policy: PolicyConfig,
    provider: Provider | None = None,
    telemetry: TelemetrySink | None = None,
) -> FastAPI:
    gateway = Gateway(policy, provider or MockProvider(), telemetry or TelemetrySink())
    app = FastAPI(title="fdai-ai-gateway local harness")
    app.state.gateway = gateway

    async def run(capability: str, request: Request, authorization: str | None) -> JSONResponse:
        try:
            payload = await request.json()
        except ValueError:
            payload = None
        text = _text(payload)
        model = payload.get("model") if isinstance(payload, dict) else None
        bearer = _bearer(authorization)
        if text is None or not isinstance(model, str):
            if gateway.authenticate(bearer) is None:
                resp = gateway.handle(GatewayRequest(capability, "", "", bearer))
                return JSONResponse(resp.body, status_code=resp.status)
            return JSONResponse({"error": {"code": "invalid_request"}}, status_code=400)
        resp = gateway.handle(GatewayRequest(capability, model, text, bearer))
        return JSONResponse(resp.body, status_code=resp.status)

    @app.post("/v1/responses")
    async def responses(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        return await run("responses", request, authorization)

    @app.post("/v1/embeddings")
    async def embeddings(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        return await run("embeddings", request, authorization)

    @app.get("/v1/models")
    def models(authorization: str | None = Header(default=None)) -> JSONResponse:
        names = gateway.list_models(_bearer(authorization))
        if names is None:
            return JSONResponse({"error": {"code": "unauthenticated"}}, status_code=401)
        return JSONResponse({"data": [{"id": n} for n in names]})

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


def app_from_file(path: str) -> FastAPI:
    return create_app(load_policy(Path(path)))


def demo_app() -> FastAPI:
    """Factory for `uvicorn --factory`. Loads the sample policy from FDAI_POLICY_FILE."""
    import os

    return app_from_file(os.environ.get("FDAI_POLICY_FILE", "tests/fixtures/sample-policy.json"))
