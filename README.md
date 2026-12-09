# fdai-ai-gateway

Controlled enterprise entry point for model APIs through Azure API Management, Entra ID, and managed-identity backend access.

**Status:** Policy and contract proposal; no gateway implementation yet. Target organization `forward-deployed-ai-lab`; current owner `marmigrace`.

Initial surface: Responses, Embeddings, Models, Health. Local demo uses a Python mock model service. See architecture, ADRs, OpenAPI, policy sequence and milestone proposal before implementation. Prompt/completion logging and semantic caching are disabled by default; quotas are configurable and sample values are not production advice.