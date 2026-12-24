# Solution overview

## Goal and first slice
Provide OpenAI-compatible Responses/Embeddings/Models APIs behind APIM. Demonstrate policy behavior against a local Python mock backend without Azure model deployment.

## Policy sequence
Validate Entra token -> resolve caller application -> authorize capability/model class -> enforce request size -> token rate/quota -> content safety -> approved backend selection -> transient-only retries/failover -> usage/latency/outcome telemetry -> standardized response/error. Never fail over after safety refusal, authentication failure, or invalid request.

## Security and operations
APIM uses managed identity to model endpoints; clients never receive backend keys. Prompt/completion logging is off. Semantic cache is optional and disabled until cache isolation/data handling are reviewed. Emit app-attributed tokens and outcome metadata without prompt text. Use configurable quotas, bounded calls, redaction, and Bicep.

## Local harness (implemented)
`src/fdai_gateway/` implements the policy sequence above as a Python pipeline: `pipeline.py` (stage order), `config.py` plus `policy.schema.json` (validated policy), `provider.py` (scripted mock), `telemetry.py` (metadata only) and `app.py` (FastAPI routes for `/v1/responses`, `/v1/embeddings`, `/v1/models`, `/health`). It demonstrates ordering and fallback rules offline; APIM and Bicep remain the deployed design. See [ADR 0006](../adr/0006-local-policy-harness.md).
