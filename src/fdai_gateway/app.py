"""FastAPI surface over the pipeline. Local use only; the provider is a mock."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from .config import PolicyConfig, load_policy
from .pipeline import Gateway, GatewayRequest, GatewayResponse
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

    # Fail-closed upper bound, not an exact size check. Escaped characters can take up to
    # 6 bytes each, and the JSON envelope adds more. A body that is valid at exactly
    # max_input_chars can still exceed this bound and get 413 at the stream stage.
    body_limit = policy.max_input_chars * 6 + 4096

    async def read_limited(request: Request) -> bytes | None:
        chunks: list[bytes] = []
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > body_limit:
                return None
            chunks.append(chunk)
        return b"".join(chunks)

    def reply(resp: GatewayResponse) -> JSONResponse:
        return JSONResponse(resp.body, status_code=resp.status)

    async def run(capability: str, request: Request, authorization: str | None) -> JSONResponse:
        bearer = _bearer(authorization)
        if gateway.authenticate(bearer) is None:  # identity first: never read the body
            return reply(gateway.refuse(capability, bearer, 401, "unauthenticated"))
        raw = await read_limited(request)
        if raw is None:
            return reply(gateway.refuse(capability, bearer, 413, "request_too_large"))
        try:
            payload = json.loads(raw)
        except (ValueError, RecursionError):
            payload = None
        text = _text(payload)
        model = payload.get("model") if isinstance(payload, dict) else None
        if text is None or not isinstance(model, str):
            return reply(gateway.refuse(capability, bearer, 400, "invalid_request"))
        # In a worker thread, so a slow backend does not hold up other requests.
        gateway_request = GatewayRequest(capability, model, text, bearer)
        return reply(await run_in_threadpool(gateway.handle, gateway_request))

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
        bearer = _bearer(authorization)
        names = gateway.list_models(bearer)
        if names is None:
            return reply(gateway.refuse("models", bearer, 401, "unauthenticated"))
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
