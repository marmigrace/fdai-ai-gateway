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

**Status:** Active. The first slice works locally: a Python harness that runs every call through the same policy steps, from identity to telemetry, against a mock provider. It shows the order of the steps and the fallback rules. It proves nothing about Azure API Management or Entra ID, and nothing is deployed.

The target organisation is `forward-deployed-ai-lab` and the current owner is `marmigrace`.

*Where it's heading:* Azure AI Gateway set up so any team can reach Foundry models and agent tools by alias, while identity, quotas, spend and telemetry stay governed in one place. One front door and one bill, instead of keys tucked under every doormat.

## Contents

- [Why this exists](#why-this-exists)
- [How it works](#how-it-works)
- [Guardrails](#guardrails)
- [Stack](#stack)
- [Roadmap](#roadmap)
- [Getting started](#getting-started)
- [Repository map](#repository-map)
- [Under the hood](#under-the-hood)
- [Checks](#checks)
- [Contributing](#contributing)
- [Security](#security)
- [Licence](#licence)
- [Part of the Forward-Deployed AI Lab](#part-of-the-forward-deployed-ai-lab)

## Why this exists

When every team calls models directly, keys end up in config files and nobody can say who spent what. Safety controls then depend on each app remembering to add them.

This project puts one policy sequence in front of every call. It checks identity first, then what the application may use, then size, quota and content safety. Only then does the call reach an approved backend. In the Azure design, the gateway uses a managed identity and clients never hold a backend key.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/diagrams/readme-flow-dark.excalidraw.svg">
  <img alt="Flow from left to right: validate the Entra token, resolve the calling application, authorise the model class, check size, quota and content safety, call the approved backend with a managed identity, then return a standard response and usage telemetry." src="./docs/diagrams/readme-flow-light.excalidraw.svg">
</picture>

The diagram shows the full design. This is what exists today:

| Step | Today | Planned |
|---|---|---|
| Identity | Fake tokens from a sample policy file | Entra ID tokens |
| Authorisation | By application, capability and model class | |
| Size and quota | An input limit and a token quota for each application. The quota holds when calls arrive together | Quota windows and resets, shared across servers |
| Content safety | A list of blocked terms | A content safety service |
| Backend | A mock provider with a time limit on each call | Foundry models, reached with a managed identity |
| Fallback | To the next approved backend, after a temporary error or a timeout only | |
| Telemetry | Outcome, attempts, timeouts, tokens and latency, held in memory | OpenTelemetry and Application Insights |
| Agent tools | | MCP tools through the same gateway |

## Guardrails

- Telemetry never records prompts, completions or credentials.
- Never fall back after a safety refusal, an authentication failure or an invalid request.
- A blocked or failed call still uses its quota. This is a sample rule.
- Sample quotas and limits are not production advice.
- Semantic caching stays off until cache isolation and data handling are reviewed.
- The harness uses a mock provider. It never calls a real model.

## Stack

**In use:** Python 3.12, uv, FastAPI, Uvicorn, JSON Schema, pytest, Ruff and mypy.

**Planned:** Azure API Management, Entra ID, managed identity, Bicep, Key Vault, OpenTelemetry and Application Insights.

## Roadmap

| | Milestone | State |
|---|---|---|
| **M1** | Policy, identity, contracts, quotas, threat model and ADRs | Written. The ADRs are still marked Proposed |
| **M2** | API Management and Bicep skeleton, local mock model and CI gates | The mock and CI are built. API Management and Bicep are planned |
| **M3** | First slice: both APIs, authorisation, standard errors and telemetry, tested against a mock | Built in the local harness, with fake tokens in place of Entra ID |
| **M4** | Token quotas, fallback, Bicep deployment and operational runbooks | Quotas and fallback are built in the harness. The rest is planned |

The full breakdown is in the [milestones](docs/roadmap/milestones.md).

## Getting started

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and the pinned dependencies for you. After that, the harness runs offline: no model, Azure account or real credentials.

Start the local server:

```sh
uv sync --all-extras
uv run uvicorn --factory fdai_gateway.app:demo_app --port 8081
```

In a second terminal, send a request. The token is a fake one from the [sample policy](tests/fixtures/sample-policy.json):

```sh
export FDAI_DEMO_TOKEN=fake-token-tiny
curl -s localhost:8081/v1/responses \
  -H "Authorization: Bearer $FDAI_DEMO_TOKEN" \
  -H 'content-type: application/json' \
  -d '{"model": "chat-small", "input": "hello"}'
```

This application has a small quota. The first three requests are answered, and the fourth gets a `quota_exceeded` error with status 429. Restart the server to reset the quota.

The [local development runbook](docs/runbooks/local-development.md) covers the policy file, the backend timeout and what the tests don't prove.

## Repository map

| Read | Why |
|---|---|
| [`src/fdai_gateway/`](src/fdai_gateway/) and [`tests/`](tests/) | The harness and its tests |
| [Sample policy](tests/fixtures/sample-policy.json) | The applications, models, quotas and limits the harness uses |
| [Solution overview](docs/architecture/solution-overview.md) | Goal, components, data flow and boundaries |
| [Architecture decisions](docs/adr/) | Language, persistence, deployment, observability, contracts |
| Contracts | [`openapi.yaml`](contracts/openapi.yaml). A test checks that it documents every status the harness returns |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| [Local development](docs/runbooks/local-development.md) | How to run the slice, and its limits |
| [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md) | How to propose changes and report issues |

## Under the hood

Six design decisions are written down as proposed ADRs. The first five describe the Azure design, which isn't built yet. The sixth describes the local harness:

| Decision | What was chosen |
|---|---|
| [Gateway technology](docs/adr/0001-language-framework.md) | Azure API Management and Bicep implement deployed policy |
| [State and cache](docs/adr/0002-persistence.md) | Gateway policies are stateless except optional external Redis-compatible semantic cache |
| [Deployment](docs/adr/0003-deployment.md) | APIM/Bicep for Azure, XML policies under version control, mock service with Docker Compose locally |
| [Observability](docs/adr/0004-observability.md) | OpenTelemetry/Application Insights record application identity, trace, token counts, latency and outcome |
| [API and policy contracts](docs/adr/0005-contracts.md) | OpenAPI 3.1 for Responses/Embeddings/Models/health |
| [Local policy harness](docs/adr/0006-local-policy-harness.md) | Portable Python harness with a mock provider, offline under pytest |

## Checks

```sh
python3 scripts/check.py
```

This checks local Markdown links, lint, types and tests. CI repeats the lint, type and test steps on every pull request, and adds a dependency audit and a secret scan. CodeQL and container scanning are started by hand.

## Contributing

This is a solo-maintained repository. Raise an issue first, then open a pull request that closes it. Read [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md) before you start.

## Security

Report a suspected vulnerability privately, as [SECURITY.md](SECURITY.md) describes.

## Licence

Released under the [MIT License](LICENSE).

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

<p align="center"><img src="assets/readme/obie-and-yuki.png" width="120" alt="Cartoon sticker of two long-haired dachshunds peeking over a laptop that shows a green tick: Yuki, cream with red speckles, on the left and Obie, black and tan, on the right. AI-generated with Gemini."><br><sub>Code review by Yuki (left) and Obie (right). Their approval process is mostly snacks. Illustration AI-generated with Gemini.</sub></p>

<p align="center"><a href="https://github.com/marmigrace"><img src="assets/readme/avatar.png" height="120" alt="Marmi's avatar, a marker caricature"></a><br><sub>Built by <a href="https://github.com/marmigrace">Marmi</a>: AI does the heavy lifting, plain code says pass or fail, and a person signs off.</sub></p>
