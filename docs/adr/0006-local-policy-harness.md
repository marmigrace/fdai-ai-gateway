# ADR 0006: Local policy harness
Status: Proposed. Owner decision recorded on issue 24.

## Decision
The policy sequence is demonstrated by a portable Python 3.12 harness (`src/fdai_gateway/`) with a scripted mock provider. It runs offline under pytest. It is not a container gateway and not a deployment. Dependencies are pinned in `uv.lock`: FastAPI, uvicorn, httpx and jsonschema at runtime; pytest, Ruff and mypy for development.

## Sequence
Identity, application and model authorisation, size, token quota, content safety, approved backend, transient-only fallback, telemetry. A denial returns at once and never reaches a backend. Only transient provider errors (`timeout`, `unavailable`, `rate_limited`) move to the next backend, bounded by `max_attempts`. The gateway waits at most `backend_timeout_seconds` for each call, then treats it as a `timeout`.

## Consequences
- The harness shows ordering and fallback rules. It does not replace the APIM XML policies or Bicep, which stay the deployed design.
- Identity is a fake bearer-token table in a fixture. It is not Entra validation.
- Quota is a per-application token counter reserved before content safety and not refunded on backend failure or timeout. A lock makes the check and the update one step, so concurrent calls in one process stay within the quota. Values are samples, not production advice.
- Each backend call runs in its own thread, because Python cannot stop a call that hangs. After a timeout the thread stays until the call returns, and its late result is dropped. A backend that hangs for ever therefore leaks one thread per call. That is acceptable for a local mock. A real client must also set its own network timeout.
- `backend_timeout_seconds` is a required policy value (owner decision on issue 28), so an older policy file without it is refused.
- Statuses 400, 413, 502 and 503 (plus 403 on embeddings and 401 on models) are documented in `contracts/openapi.yaml` 0.2.0, an additive change approved by the owner. A contract test checks that every status the harness returns is documented.
