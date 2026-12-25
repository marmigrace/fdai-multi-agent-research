<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.svg">
  <img src="assets/readme/hero-light.svg" width="100%" alt="Multi-Agent Research, part of the Forward-Deployed AI Lab: controlled research that compares evidence, verifies claims and produces cited reports, and measures multi-agent against a single-agent baseline.">
</picture>

<h1 align="center">Multi-Agent Research</h1>

<p align="center">
  <img src="https://img.shields.io/badge/lab-Forward--Deployed%20AI-2B6A8F?style=flat-square" alt="Forward-Deployed AI Lab">
  <img src="https://img.shields.io/badge/status-first%20slice%2C%20simulated-B26B00?style=flat-square" alt="Status: first slice, simulated">
  <img src="https://img.shields.io/badge/data-synthetic%20only-A0473A?style=flat-square" alt="Data: synthetic only">
  <img src="https://img.shields.io/badge/project-Multi--Agent%20Research-5B6773?style=flat-square" alt="Project: Multi-Agent Research">
</p>

<p align="center">
  <a href="#why-this-exists">Why</a> |
  <a href="#how-it-will-work">How it works</a> |
  <a href="#guardrails">Guardrails</a> |
  <a href="#getting-started">Getting started</a> |
  <a href="#roadmap">Roadmap</a> |
  <a href="#repository-map">Map</a> |
  <a href="#contributing">Contributing</a> |
  <a href="#part-of-the-forward-deployed-ai-lab">The lab</a>
</p>

**Research reports where every claim has a source, and an honest test of whether more agents help.**

**Status:** Active. The first slice (FDAI-08) is implemented against synthetic sources and a deterministic stub model. Nothing here is measured on a real model, and the comparison below is a simulation.

The rest below is still the plan. The target organisation is `forward-deployed-ai-lab` and the current owner is `marmigrace`.

*Where it's heading:* multi-agent research judged on evidence, not vibes. It will be measured against a single-agent baseline. If one agent turns out to be enough, I'll say so and retire a few of my favourite diagrams.

## Why this exists

Multi-agent systems are often sold on vibes. Agents quote each other as if that were evidence. Contradictions get averaged away and nobody checks whether the extra agents beat one good prompt.

A deterministic supervisor will control research, analysis, verification and reporting. Agents will exchange typed state. Another agent's statement is never source evidence. The same task will run against a single-agent baseline so the comparison is fair.

## How it will work

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/diagrams/readme-flow-dark.excalidraw.svg">
  <img alt="Flow from left to right: research from approved sources, then analysis into candidate claims, then verification of each claim against evidence, then contradictions kept visible, ending in a cited report with its assumptions shown." src="./docs/diagrams/readme-flow-light.excalidraw.svg">
</picture>

The first slice will be one bounded research request, source and evidence capture, claim verification and a cited report, with tests for unsupported claims and contradictions.

## Guardrails

- Material claims need evidence or an explicit inference label.
- Sources are deduplicated while contradictory evidence is kept.
- Rounds, calls and cost are bounded by the supervisor, which never creates evidence.
- Single-agent and multi-agent runs use identical tasks, models and source sets.
- Synthetic, approved sources only.

## Planned stack

The first slice uses Python 3.12 standard library only, with no runtime dependencies and a deterministic stub model ([ADR 0001](docs/adr/0001-language-framework.md)). FastAPI, LangGraph and Pydantic are later options, to adopt once a real model and service boundary exist. PostgreSQL, structured outputs, OpenTelemetry and optional RAG and evaluation adapters are planned, not built.

Review the architecture, ADRs, contracts, threat model and milestones before implementing.

## Getting started

Run it: `uv sync --all-extras`, then `make test` and `make compare` (rewrites the results file; `python3 scripts/check.py` runs every check). The simulated single-pass vs staged result is in [`docs/evals/single-vs-staged.md`](docs/evals/single-vs-staged.md). The code is stdlib-only at runtime, in `src/fdai_research/`.

Then read the [solution overview](docs/architecture/solution-overview.md), then the [architecture decisions](docs/adr/), contracts ([`claim.schema.json`](contracts/claim.schema.json) and [`openapi.yaml`](contracts/openapi.yaml)), [threat model](docs/threat-model/README.md) and [milestones](docs/roadmap/milestones.md).

The [local development runbook](docs/runbooks/local-development.md) is the plan for once it's built. Run a bounded local research request and compare single-agent and multi-agent baselines with identical inputs. Inspect claim-evidence links, contradictions, iteration limits and cost before sharing reports.

## Under the hood

Five design decisions are already written down as proposed ADRs:

| Decision | What was chosen |
|---|---|
| [Language and orchestration](docs/adr/0001-language-framework.md) | Python 3.12 standard library only for the first slice (amended); FastAPI, LangGraph and Pydantic deferred |
| [Persistence](docs/adr/0002-persistence.md) | PostgreSQL for requests, source/evidence, claims/links, contradictions, agent runs and report versions |
| [Deployment](docs/adr/0003-deployment.md) | Docker Compose for local services |
| [Observability](docs/adr/0004-observability.md) | OpenTelemetry trace/run/agent IDs, timing, call/token usage and outcomes |
| [Evidence and report contracts](docs/adr/0005-contracts.md) | OpenAPI 3.1 plus JSON Schema for evidence/claims/report |

The quality gates already in `.github/workflows/` are CI, CodeQL code scanning, container image scanning and a release workflow. Most jobs only do real work once code exists. A dev container, Docker Compose file and `.env.example` are ready for local development.

The project is meant to show multi-agent orchestration with a deterministic supervisor, typed state, claim-to-evidence provenance and fair benchmark design.

## Roadmap

| | Milestone |
|---|---|
| **M1** | Review typed state, source/evidence contracts, trust boundaries, budgets, ADRs and benchmark protocol |
| **M2** | Build synthetic approved-source fixtures, PostgreSQL schema proposal, local environment and CI/security gates |
| **M3** | First slice: one bounded research request, source/evidence capture, claim verification and cited report; test unsupported claims and contradictions |
| **M4** | Implement single-agent baseline and multi-agent comparison; report evidence coverage, unsupported claims, latency, tokens/cost and human preference with reproducible configs |

Full breakdown: [milestones](docs/roadmap/milestones.md).

## Repository map

| Read | Why |
|---|---|
| [Solution overview](docs/architecture/solution-overview.md) | Goal, components, data flow and boundaries |
| [Architecture decisions](docs/adr/) | Language, persistence, deployment, observability, contracts |
| Contracts | [`claim.schema.json`](contracts/claim.schema.json), [`openapi.yaml`](contracts/openapi.yaml) |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| Runbooks | [local development](docs/runbooks/local-development.md) |
| [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md) | How to propose changes and report issues |

## Checks

Run `make lint typecheck test` before you push. CI runs the baseline check on every pull request.

## Contributing

This is a solo-maintained repository. Raise an issue first, then open a pull request that closes it. Read [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md) before you start. Report vulnerabilities as [SECURITY.md](SECURITY.md) describes.

## Licence

No licence is granted. All rights reserved.

## Part of the Forward-Deployed AI Lab

Nine small, honest projects that show how AI gets deployed inside an enterprise: governed, measured and safe to run.

| | Project | What it shows |
|---|---|---|
|  | [Enterprise RAG](https://github.com/marmigrace/fdai-enterprise-rag) | Policy answers with verified citations |
|  | [Agentic Workflows](https://github.com/marmigrace/fdai-agentic-workflows) | Durable investigations, human-approved writes |
| ⭐ | **Multi-Agent Research** | Cited reports; does more agents help? |
|  | [LLM Evaluation](https://github.com/marmigrace/fdai-llm-evaluation) | Reproducible evals for RAG and agents |
|  | [AI Gateway](https://github.com/marmigrace/fdai-ai-gateway) | One governed front door to model APIs |
|  | [AI FinOps](https://github.com/marmigrace/fdai-ai-finops) | What AI costs, and what it delivered |
|  | [Incident Investigator](https://github.com/marmigrace/fdai-incident-investigator) | Read-only, evidence-backed incident analysis |
|  | [Enterprise Integration](https://github.com/marmigrace/fdai-enterprise-integration) | Event-driven contract processing |
|  | [FDAI Portfolio](https://github.com/marmigrace/fdai-portfolio) | The catalogue and case studies for all nine |

---

<p align="center"><img src="assets/readme/obie-and-yuki.png" width="120" alt="Cartoon sticker of two long-haired dachshunds peeking over a laptop that shows a green tick: Yuki, cream with red speckles, on the left and Obie, black and tan, on the right. AI-generated with Gemini."><br><sub>Code review by Yuki (left) and Obie (right). Their approval process is mostly snacks. Illustration AI-generated with Gemini.</sub></p>

<p align="center"><a href="https://github.com/marmigrace"><img src="assets/readme/avatar.png" height="120" alt="Marmi's avatar, a marker caricature"></a><br><sub>Built by <a href="https://github.com/marmigrace">Marmi</a>: AI does the heavy lifting, plain code says pass or fail, and a person signs off.</sub></p>
