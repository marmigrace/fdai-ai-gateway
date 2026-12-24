# Threat model status
Review required before deployment. Assess client/backend identity, credential exposure, model authorization, quota abuse, prompt injection/safety response, cache isolation, telemetry leakage, and failover behavior. No production keys in source.

## Local harness coverage (not a deployment review)
| Risk | Harness behaviour | Test evidence | Not covered |
|---|---|---|---|
| Unauthenticated caller | 401 before anything else | `test_missing_token_is_401` | Real Entra validation, token expiry, signature |
| Model or capability not granted | 403 before quota or safety | `test_authorisation_precedes_quota_and_safety` | Real role mapping |
| Quota abuse | Per-app token reserve, 429 | `test_quota_exhaustion_is_429_without_backend_call` | Windows, resets, distributed counters, races |
| Oversize input | 413, not charged | `test_oversize_is_413_and_not_charged` | Streaming bodies |
| Unsafe content | Fixture blocklist, 400 | `test_blocked_term_is_400_without_backend_call` | A real content-safety service, prompt injection |
| Failover abuse | Transient errors only, bounded | `test_permanent_backend_error_does_not_fall_back` | Real provider error taxonomy |
| Telemetry leakage | Metadata only | `test_telemetry_has_metadata_and_no_content` | Real exporters, error and log paths in other layers |
| Credential exposure | Fake tokens, no backend keys | fixture review | Key Vault, managed identity |

Known harness limits: a request blocked by content safety still consumes reserved quota, and quota is not refunded on backend failure. Cache isolation is out of scope: no cache exists.
