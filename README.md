<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.svg">
  <img src="assets/readme/hero-light.svg" width="100%" alt="AI Gateway, part of the Forward-Deployed AI Lab: Azure AI Gateway as the single governed entry point for models and agent tools. Apps, agents and copilots call stable model aliases and federated MCP tools; the gateway applies shared access and consumption controls, tracks estimated model spend, keeps app credentials separate from backend credentials and emits telemetry, then routes to Microsoft Foundry models, compatible custom providers and MCP servers over a private network.">
</picture>

<h1 align="center">AI Gateway</h1>

<p align="center">
  <img src="https://img.shields.io/badge/lab-Forward--Deployed%20AI-2B6A8F?style=flat-square" alt="Forward-Deployed AI Lab">
  <img src="https://img.shields.io/badge/status-local%20harness%20only-B26B00?style=flat-square" alt="Status: local harness only">
  <img src="https://img.shields.io/badge/data-synthetic%20only-A0473A?style=flat-square" alt="Data: synthetic only">
  <img src="https://img.shields.io/badge/project-AI%20Gateway-5B6773?style=flat-square" alt="Project: AI Gateway">
</p>

**Azure AI Gateway as the one governed entry point for models and MCP tools, with stable model aliases, shared access and consumption controls and spend you can see.**

It's heading towards Azure AI Gateway set up so any team can reach Foundry models and agent tools by alias, while identity, quotas, spend and telemetry stay governed in one place. One front door and one bill, instead of keys tucked under every doormat.

**Status:** Active. A local, offline Python policy harness with a mock provider exists. The architecture and contracts are still a proposal, and nothing is deployed to Azure.

The target organisation is `forward-deployed-ai-lab` and the current owner is `marmigrace`. Everything below is a plan.

## Contents

- [Why this exists](#why-this-exists)
- [How it will work](#how-it-will-work)
- [Guardrails](#guardrails)
- [Planned stack](#planned-stack)
- [Roadmap](#roadmap)
- [Getting started](#getting-started)
- [Repository map](#repository-map)
- [Under the hood](#under-the-hood)
- [Contributing](#contributing)
- [Licence](#licence)
- [Part of the Forward-Deployed AI Lab](#part-of-the-forward-deployed-ai-lab)

## Why this exists

When every team calls models directly, keys end up in config files and nobody can say who spent what. Safety controls then depend on each app remembering to add them.

The gateway will put one policy sequence in front of every call. It starts with identity, then authorisation by application and model class, then size and quota limits and content safety. Only then does the call reach an approved backend, by managed identity. Clients will never hold a backend key.

## How it will work

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/diagrams/readme-flow-dark.excalidraw.svg">
  <img alt="Flow from left to right: validate the Entra token, resolve the calling application, authorise the model class, check size, quota and content safety, call the approved backend with a managed identity, then return a standard response and usage telemetry." src="./docs/diagrams/readme-flow-light.excalidraw.svg">
</picture>

The first slice will put Responses and Embeddings behind APIM with the Entra auth contract, application and model authorisation, standardised errors and usage telemetry. Every policy will be tested against the mock backend.

## Guardrails

- Prompt and completion logging is off by default.
- Semantic caching is disabled until cache isolation and data handling are reviewed.
- Never fail over after a safety refusal, authentication failure or invalid request. Retries are transient-only.
- Quotas are configurable and sample values are not production advice.
- The local demo uses a Python mock model service. It doesn't use a deployed model.

## Planned stack

Azure API Management, Entra ID, managed identity, Bicep, a Python mock model service and OpenAI-compatible Responses, Embeddings, Models and Health APIs.

## Roadmap

| | Milestone |
|---|---|
| **M1** | Review policy, identity, contracts, quota config, threat model and ADRs |
| **M2** | Build Bicep/APIM policy skeleton, local mock model, Compose/devcontainer, and CI/security gates |
| **M3** | First slice: Responses/Embeddings, Entra auth contract, application/model authorization, standardized errors, usage telemetry; test all policies against mock backend |
| **M4** | Add token quotas, transient-only failover, Bicep deployment and operational runbooks. Consider semantic caching only after explicit isolation review |

The full breakdown is in the [milestones](docs/roadmap/milestones.md).

## Getting started

The local harness needs [uv](https://docs.astral.sh/uv/) and Python 3.12. It is offline and uses a mock provider only.

```
uv sync
make lint typecheck test test-integration
python3 scripts/check.py
uv run uvicorn --factory fdai_gateway.app:demo_app --port 8081
```

The harness runs the policy sequence in order: identity, application and model authorisation, size and quotas, content safety, an approved backend, transient-only fallback and telemetry. Its tests do not prove Entra token validation, APIM policy behaviour, managed identity or any Azure deployment. See [local development](docs/runbooks/local-development.md) for what is and is not covered.

## Repository map

| Read | Why |
|---|---|
| [Solution overview](docs/architecture/solution-overview.md) | Goal, components, data flow and boundaries |
| [Architecture decisions](docs/adr/) | Language, persistence, deployment, observability, contracts |
| Contracts | [`openapi.yaml`](contracts/openapi.yaml) |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| Harness code | [`src/fdai_gateway/`](src/fdai_gateway/) and [`tests/`](tests/) |
| Runbooks | [local development](docs/runbooks/local-development.md) |
| [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md) | How to propose changes and report issues |

## Under the hood

Six design decisions are written down as proposed ADRs. The first five are the original proposal:

| Decision | What was chosen |
|---|---|
| [Gateway technology](docs/adr/0001-language-framework.md) | Azure API Management and Bicep implement deployed policy |
| [State and cache](docs/adr/0002-persistence.md) | Gateway policies are stateless except optional external Redis-compatible semantic cache |
| [Deployment](docs/adr/0003-deployment.md) | APIM/Bicep for Azure, XML policies under version control, mock service with Docker Compose locally |
| [Observability](docs/adr/0004-observability.md) | OpenTelemetry/Application Insights record application identity, trace, token counts, latency and outcome |
| [API and policy contracts](docs/adr/0005-contracts.md) | OpenAPI 3.1 for Responses/Embeddings/Models/health |
| [Local policy harness](docs/adr/0006-local-policy-harness.md) | Portable Python harness with a mock provider, offline under pytest |

The quality gates already in `.github/workflows/` are CI, CodeQL code scanning, container image scanning and a release workflow. Most jobs only do real work once code exists. A dev container, Docker Compose file and `.env.example` are ready for local development.

## Contributing

Changes start with an issue. Open a pull request that closes it, and run `make lint typecheck test` before you push. Read [AGENTS.md](AGENTS.md) for the agent instructions and [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution rules. To report a suspected vulnerability, follow [SECURITY.md](SECURITY.md).

## Licence

No licence is granted. All rights reserved.

## Part of the Forward-Deployed AI Lab

Nine small, honest projects that show how AI gets deployed inside an enterprise.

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

<p align="center"><img src="assets/readme/obie-and-yuki.png" width="120" alt="Cartoon sticker of two long-haired dachshunds peeking over a laptop that shows a green tick: Yuki, cream with red speckles, on the left and Obie, black and tan, on the right. AI-generated with Gemini."><br><sub>Code review by Yuki (left) and Obie (right). Their approval process is mostly snacks. Illustration AI-generated with Gemini.</sub></p>

<p align="center"><a href="https://github.com/marmigrace"><img src="assets/readme/avatar.png" height="120" alt="Marmi's avatar, a marker caricature"></a><br><sub>Built by <a href="https://github.com/marmigrace">Marmi</a>: AI does the heavy lifting, plain code says pass or fail, and a person signs off.</sub></p>
