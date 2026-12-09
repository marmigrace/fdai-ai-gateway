<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.svg">
  <img src="assets/readme/hero-light.svg" width="100%" alt="AI Gateway, part of the Forward-Deployed AI Lab: a controlled enterprise entry point for model APIs through Azure API Management. Proposal, no code yet. Each call validates an Entra ID token, authorises the application and model, enforces size, quota and content safety, then reaches an approved backend through managed identity.">
</picture>

<h1 align="center">AI Gateway</h1>

<p align="center">
  <img src="https://img.shields.io/badge/lab-Forward--Deployed%20AI-2B6A8F?style=flat-square" alt="Forward-Deployed AI Lab">
  <img src="https://img.shields.io/badge/status-proposal%2C%20no%20code%20yet-B26B00?style=flat-square" alt="Status: proposal, no code yet">
  <img src="https://img.shields.io/badge/data-synthetic%20only-A0473A?style=flat-square" alt="Data: synthetic only">
  <img src="https://img.shields.io/badge/project-AI%20Gateway-5B6773?style=flat-square" alt="Project: AI Gateway">
</p>

<p align="center">
  <a href="#why-this-exists">Why</a> ·
  <a href="#how-it-will-work">How it works</a> ·
  <a href="#guardrails">Guardrails</a> ·
  <a href="#roadmap">Roadmap</a> ·
  <a href="#repository-map">Map</a> ·
  <a href="#part-of-the-forward-deployed-ai-lab">The lab</a>
</p>

**A controlled enterprise entry point for model APIs through Azure API Management, Entra ID and managed identity.**

> **Status:** architecture and contract proposal; nothing is implemented yet. Target organisation `forward-deployed-ai-lab`; current owner `marmigrace`. Everything below is the plan, not a result.

## Why this exists

When every team calls models directly, keys end up in config files, nobody can say who spent what, and safety controls depend on each app remembering to add them.

The gateway puts one policy sequence in front of every call: identity first, then authorisation by application and model class, size and quota limits, content safety, and only then an approved backend reached by managed identity. Clients never hold a backend key.

## How it will work

```mermaid
flowchart LR
    A["Validate<br/>Entra token"]
    B["Resolve caller<br/>application"]
    C["Authorise model<br/>class"]
    D["Size, quota,<br/>content safety"]
    E["Approved backend<br/>managed identity"]
    F(["Standard response<br/>and usage telemetry"])
    A --> B --> C --> D --> E --> F
    classDef step fill:#E3EEF5,stroke:#2B6A8F,color:#14202B
    classDef ok fill:#E2F2EA,stroke:#2E7D5B,color:#14202B
    class A,B,C,D,E step
    class F ok
```

**First slice:** Responses and Embeddings behind APIM with the Entra auth contract, application and model authorisation, standardised errors and usage telemetry, with every policy tested against the mock backend.

## Guardrails

- Prompt and completion logging is off by default.
- Semantic caching is disabled until cache isolation and data handling are reviewed.
- Never fail over after a safety refusal, authentication failure or invalid request; retries are transient-only.
- Quotas are configurable; sample values are not production advice.
- The local demo uses a Python mock model service, not a deployed model.

## Planned stack

Azure API Management · Entra ID · managed identity · Bicep · Python mock model service · OpenAI-compatible Responses, Embeddings, Models and Health APIs

Review the architecture, ADRs, contracts, threat model and milestones before implementing.

## Roadmap

| | Milestone |
|---|---|
| **M1** | Review policy, identity, contracts, quota config, threat model and ADRs |
| **M2** | Build Bicep/APIM policy skeleton, local mock model, Compose/devcontainer, and CI/security gates |
| **M3** | First slice: Responses/Embeddings, Entra auth contract, application/model authorization, standardized errors, usage telemetry; test all policies against mock backend |
| **M4** | Add token quotas, transient-only failover, Bicep deployment and operational runbooks. Consider semantic caching only after explicit isolation review |

Full breakdown: [milestones](docs/roadmap/milestones.md).

## Repository map

| Read | Why |
|---|---|
| [Solution overview](docs/architecture/solution-overview.md) | Goal, components, data flow and boundaries |
| [Architecture decisions](docs/adr/) | Language, persistence, deployment, observability, contracts |
| Contracts | [`openapi.yaml`](contracts/openapi.yaml) |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| Runbooks | [local development](docs/runbooks/local-development.md) |
| [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) | How to propose changes and report issues |

## Part of the Forward-Deployed AI Lab

Nine small, honest projects that show how AI gets deployed inside an enterprise: governed, measured and safe to run.

| | Project | What it shows |
|---|---|---|
|  | [Enterprise RAG](https://github.com/marmigrace/fdai-enterprise-rag) | Policy answers with verified citations |
|  | [Agentic Workflows](https://github.com/marmigrace/fdai-agentic-workflows) | Durable investigations, human-approved writes |
|  | [Multi-Agent Research](https://github.com/marmigrace/fdai-multi-agent-research) | Cited reports; does more agents help? |
|  | [LLM Evaluation](https://github.com/marmigrace/fdai-llm-evaluation) | Reproducible evals for RAG and agents |
| ⭐ | **AI Gateway** | One governed front door to model APIs |
|  | [AI FinOps](https://github.com/marmigrace/fdai-ai-finops) | What AI costs, and what it delivered |
|  | [Incident Investigator](https://github.com/marmigrace/fdai-incident-investigator) | Read-only, evidence-backed incident analysis |
|  | [Enterprise Integration](https://github.com/marmigrace/fdai-enterprise-integration) | Event-driven contract processing |
|  | [FDAI Portfolio](https://github.com/marmigrace/fdai-portfolio) | The catalogue and case studies for all nine |

---

<p align="center"><sub>Built by <a href="https://github.com/marmigrace">Marmi</a>: AI does the heavy lifting, plain code says pass or fail, and a person signs off.</sub></p>
