# Case study status

Not published. Document gateway policy, identity, authorization, quota and failover behavior only after tests against the mock backend. Include measured test evidence, security limitations, and no invented production quota recommendations.

## Evidence so far
The local harness has deterministic tests for every policy stage and for transient-only fallback (see the [runbook](../runbooks/local-development.md) and [threat model](../threat-model/README.md)). They run offline against a mock provider. There are no production measurements, no real identity checks and no quota recommendations.
