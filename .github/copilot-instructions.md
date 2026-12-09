# Repository instructions

Read [AGENTS.md](../AGENTS.md) first, starting with its Start here section.

Review architecture, APIM/OpenAPI contracts, ADRs, threat model and policy tests before application code. Use APIM, Bicep, policy XML, Entra ID, managed identity, OpenTelemetry and a Python mock backend. Keep policy behavior testable locally.

Validate identity, resolve application, authorize capability/model class, enforce request size and quotas, apply content safety, route to approved backend, retry/failover only transient failures, emit redacted usage telemetry, and standardize errors. Never expose backend keys. Do not fail over on refusals, auth failures, or invalid requests. Disable prompt/completion logging and semantic cache by default. Cache requires explicit isolation and data-handling review. Quotas are configurable; never claim sample quotas are production guidance.