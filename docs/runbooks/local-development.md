# Local development runbook

The local harness is a Python 3.12 policy pipeline with a mock provider. It is offline. It never calls a real model, never uses real identities and holds no secrets.

## Run
1. Install [uv](https://docs.astral.sh/uv/), then `uv sync`.
2. `make lint typecheck test test-integration` (or `python3 scripts/check.py` for everything, including Markdown links).
3. Optional local server: `uv run uvicorn --factory fdai_gateway.app:demo_app --port 8081`. It loads `tests/fixtures/sample-policy.json`; set `FDAI_POLICY_FILE` to use another file. Use a token from that file as `FDAI_DEMO_TOKEN`.

```
curl -s localhost:8081/v1/responses \
  -H "Authorization: Bearer $FDAI_DEMO_TOKEN" \
  -H 'content-type: application/json' \
  -d '{"model": "chat-small", "input": "hello"}'
```

The tokens in the fixture are fake strings. Never put a real credential in a policy file.

## What the tests cover
Each policy stage has tests: identity (401), authorisation (403), size (413), quota (429), content safety (400), backend errors (502, 503), fallback on transient errors only, no fallback after a policy denial, bounded attempts and telemetry without content. Concurrent calls stay within the quota, and a backend that hangs is dropped after the timeout.

## Backend timeout
`backend_timeout_seconds` in the policy file is required and applies to each backend call. The sample value is 2. The longest wait for backends is `max_attempts` multiplied by this value. A timed-out call moves to the next approved backend and does not get its quota back. The `timeouts` field in telemetry counts the calls that timed out. The policy file accepts values above 0 and up to 60.

## What they do not cover
Entra token validation, APIM policy XML, Bicep, managed identity, a real content-safety service, real provider behaviour, stopping a hung call (only the wait ends), quota shared across processes, quota windows and resets, and any deployment. Quota numbers are samples.

## Stopping
`make up` and `make down` (Docker Compose) are unchanged and not needed by the harness. Stop uvicorn with Ctrl+C.
