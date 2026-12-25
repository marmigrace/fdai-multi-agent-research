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

**Research reports where every claim has a source, and an honest test of whether more agents help.**

**Status:** Active. The first slice works locally: a supervisor takes a question through research, analysis, verification and a cited report, and compares that with a single pass. The model is a stub that replays scripted drafts. The comparison is a simulation, and says nothing about whether more agents help on a real model.

The target organisation is `forward-deployed-ai-lab` and the current owner is `marmigrace`.

*Where it's heading:* multi-agent research judged on evidence, not vibes. It will be measured against a single-agent baseline. If one agent turns out to be enough, I'll say so and retire a few of my favourite diagrams.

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

Multi-agent systems are often sold on vibes. Agents quote each other as if that were evidence. Contradictions get averaged away and nobody checks whether the extra agents beat one good prompt.

Here a deterministic supervisor controls every step, and the steps exchange typed state. Another agent's statement is never source evidence. The same tasks also run as a single pass, with the same sources and limits.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/diagrams/readme-flow-dark.excalidraw.svg">
  <img alt="Flow from left to right: research from approved sources, then analysis into candidate claims, then verification of each claim against evidence, then contradictions kept visible, ending in a cited report with its assumptions shown." src="./docs/diagrams/readme-flow-light.excalidraw.svg">
</picture>

The diagram shows the full design. This is what exists today:

| Step | Today | Planned |
|---|---|---|
| Research | Fixed synthetic sources from a file | Approved sources through the RAG service |
| Analysis | A stub model that replays scripted drafts. It is the only step that calls a model | A real model through the AI gateway |
| Verification | Code checks each claim against its quoted evidence. A claim that fails is withheld | |
| Contradictions | Flagged on the claims they affect | |
| Report | Cited claims, with inferences labelled | Stored report versions |
| Comparison | Single pass against the staged supervisor, on three synthetic tasks | A fair test on real models, with human preference |

## Guardrails

- Material claims need evidence or an explicit inference label.
- Sources are deduplicated while contradictory evidence is kept.
- The supervisor limits rounds, model calls, retries and time, and never creates evidence.
- Both strategies use identical tasks, sources and limits.
- Synthetic, approved sources only.

## Stack

**In use:** Python 3.12, uv, pytest, Ruff and mypy. The slice has no runtime dependencies.

**Later options:** FastAPI, LangGraph and Pydantic, once there is a real model and a service to run ([ADR 0001](docs/adr/0001-language-framework.md)).

**Planned:** PostgreSQL, OpenTelemetry, and optional adapters for the RAG and evaluation projects.

## Roadmap

| | Milestone | State |
|---|---|---|
| **M1** | Typed state, contracts, trust boundaries, budgets, ADRs and benchmark protocol | Written. The ADRs are still marked Proposed |
| **M2** | Synthetic sources, PostgreSQL schema proposal, local environment and CI gates | Sources and CI are built. PostgreSQL is planned |
| **M3** | First slice: one bounded request, claim verification and a cited report | Built with a stub model |
| **M4** | Single-agent and multi-agent comparison | Simulated with the stub. Real models and human preference are planned |

The full breakdown is in the [milestones](docs/roadmap/milestones.md).

## Getting started

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and the pinned dependencies for you. After that, the slice runs offline: no model, credentials or spend.

```sh
uv sync --all-extras
make compare
```

This runs both strategies and rewrites the [comparison](docs/evals/single-vs-staged.md). If nothing changed, the file stays the same. In the simulation:

| | Single pass | Staged supervisor |
|---|---|---|
| Published claims | 11 | 8 |
| Unsupported claims published | 5 | 0 |
| Model calls | 4 | 6 |

The single pass skips verification by design, so it was always going to publish more unsupported claims. The table shows that the verifier works. It doesn't show that more agents are better.

## Repository map

| Read | Why |
|---|---|
| [`src/fdai_research/`](src/fdai_research/) and [`tests/`](tests/) | The supervisor, the verifier and their tests |
| [`fixtures/`](fixtures/) | The synthetic tasks, sources and scripted drafts |
| [Comparison](docs/evals/single-vs-staged.md) | The full simulated result, its assumptions and its limits |
| [Solution overview](docs/architecture/solution-overview.md) | Goal, components, data flow and boundaries |
| [Architecture decisions](docs/adr/) | Language, persistence, deployment, observability, contracts |
| Contracts | [`claim.schema.json`](contracts/claim.schema.json) and [`openapi.yaml`](contracts/openapi.yaml), a proposal |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| [Local development](docs/runbooks/local-development.md) | How to run the slice, and its limits |
| [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md) | How to propose changes and report issues |

## Under the hood

Five design decisions are written down as proposed ADRs. Some describe parts that aren't built yet:

| Decision | What was chosen |
|---|---|
| [Language and orchestration](docs/adr/0001-language-framework.md) | Python 3.12 standard library only for the first slice (amended); FastAPI, LangGraph and Pydantic deferred |
| [Persistence](docs/adr/0002-persistence.md) | PostgreSQL for requests, source/evidence, claims/links, contradictions, agent runs and report versions |
| [Deployment](docs/adr/0003-deployment.md) | Docker Compose for local services |
| [Observability](docs/adr/0004-observability.md) | OpenTelemetry trace/run/agent IDs, timing, call/token usage and outcomes |
| [Evidence and report contracts](docs/adr/0005-contracts.md) | OpenAPI 3.1 plus JSON Schema for evidence/claims/report |

## Checks

```sh
python3 scripts/check.py
```

This checks local Markdown links, lint, types and tests, and audits the dependencies, which needs a network connection. CI repeats these steps on every pull request, except the link check, and adds a secret scan. CodeQL and container scanning are started by hand.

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
