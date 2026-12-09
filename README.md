<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.svg">
  <img src="assets/readme/hero-light.svg" width="100%" alt="AI Gateway, part of the Forward-Deployed AI Lab: Azure AI Gateway as the single governed entry point for models and agent tools. Apps, agents and copilots call stable model aliases and federated MCP tools; the gateway applies shared access and consumption controls, tracks estimated model spend, keeps app credentials separate from backend credentials and emits telemetry, then routes to Microsoft Foundry models, compatible custom providers and MCP servers over a private network.">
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

**Azure AI Gateway as the one governed entry point for models and MCP tools: stable model aliases, shared access and consumption controls, and spend you can see.**

*Where it's heading:* Azure AI Gateway set up so any team can reach Foundry models and agent tools by alias, while identity, quotas, spend and telemetry stay governed in one place.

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

## Under the hood

Five design decisions are already written down as proposed ADRs:

| Decision | What was chosen |
|---|---|
| [Gateway technology](docs/adr/0001-language-framework.md) | Azure API Management and Bicep implement deployed policy |
| [State and cache](docs/adr/0002-persistence.md) | Gateway policies are stateless except optional external Redis-compatible semantic cache |
| [Deployment](docs/adr/0003-deployment.md) | APIM/Bicep for Azure, XML policies under version control, mock service with Docker Compose locally |
| [Observability](docs/adr/0004-observability.md) | OpenTelemetry/Application Insights record application identity, trace, token counts, latency and outcome |
| [API and policy contracts](docs/adr/0005-contracts.md) | OpenAPI 3.1 for Responses/Embeddings/Models/health |

**Quality gates already in `.github/workflows/`:** CI, CodeQL code scanning, container image scanning and a release workflow; most jobs only do real work once code exists. A dev container, Docker Compose file and `.env.example` are ready for local development.

**Engineering on show:** API Management policy design, Entra ID and managed identity, quota and content-safety controls, safe failover rules.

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

<p align="center"><a href="https://github.com/marmigrace"><img src="assets/readme/avatar.png" height="120" alt="Marmi's avatar, a marker caricature"></a><br><sub>Built by <a href="https://github.com/marmigrace">Marmi</a>: AI does the heavy lifting, plain code says pass or fail, and a person signs off.</sub></p>
