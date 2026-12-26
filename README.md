<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.svg">
  <img src="assets/readme/hero-light.svg" width="100%" alt="Multi-Agent Research, part of the Forward-Deployed AI Lab: controlled research that compares evidence, verifies claims and produces cited reports, and measures multi-agent against a single-agent baseline.">
</picture>

<h1 align="center">Multi-Agent Research</h1>

<p align="center">
  <img src="https://img.shields.io/badge/lab-Forward--Deployed%20AI-14202B?style=flat-square" alt="Forward-Deployed AI Lab">
  <img src="https://img.shields.io/badge/status-first%20slice%2C%20simulated-2B6A8F?style=flat-square" alt="Status: first slice, simulated">
  <img src="https://img.shields.io/badge/data-synthetic%20only-5B6773?style=flat-square" alt="Data: synthetic only">
</p>

**Research reports where each claim cites a source or is labelled as inference, and a fair way to ask whether more agents help.**

**Status:** Active. The first slice works locally: a supervisor takes a question through research, analysis, verification and a cited report, and compares that with a single pass. The model is a stub that replays scripted drafts. The comparison is a simulation, and says nothing about whether more agents help on a real model.

*Where it's heading:* multi-agent research judged on evidence, not vibes. It will be measured against a single-agent baseline. If one agent turns out to be enough, I'll say so and retire a few of my favourite diagrams.

## Contents

- [Why this exists](#why-this-exists)
- [How it works](#how-it-works)
- [Guardrails](#guardrails)
- [Stack](#stack)
- [Roadmap](#roadmap)
- [Getting started](#getting-started)
- [Repository map](#repository-map)
- [Checks](#checks)
- [Contributing](#contributing)
- [Security](#security)
- [Licence](#licence)
- [Part of the Forward-Deployed AI Lab](#part-of-the-forward-deployed-ai-lab)

## Why this exists

I've had to compare products to replace one that was about to run out of support. Finding claims was easy. Every product has a page full of them. The work was in checking.

Adding more AI agents gives you more claims. This project asks whether it also gives you better answers, and is prepared to hear no.

Multi-agent systems are often sold on vibes. Agents quote each other as if that were evidence. Contradictions get averaged away and nobody checks whether the extra agents beat one good prompt.

Here a deterministic supervisor controls every step, and the steps exchange typed state. Another agent's statement is never source evidence. The same tasks also run as a single pass, with the same screened sources and limits, both with and without the verifier.

**What it shows:** claim checking, fair comparison and controlled agents.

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
| Verification | Code checks that the quote is in an approved source, shares enough words with the claim and contains its figures. A claim that fails is withheld. This finds missing evidence. It can't tell whether a claim is true | |
| Contradictions | Flagged on the claims they affect | |
| Report | Cited claims, with inferences labelled | Stored report versions |
| Comparison | Single pass, single pass with the verifier, and the staged supervisor, on three synthetic tasks | A fair test on real models, with human preference |

## Guardrails

- Material claims need evidence or an explicit inference label.
- Sources are deduplicated while contradictory evidence is kept.
- The supervisor limits rounds, model calls, retries and time, and never creates evidence.
- Every strategy gets identical tasks, screened sources and limits. The single pass with the verifier is held to one round.
- Synthetic, approved sources only.

## Stack

**In use:** Python 3.12, uv, pytest, Ruff and mypy. The slice has no runtime dependencies.

**Later options:** FastAPI, LangGraph and Pydantic, once there is a real model and a service to run ([ADR 0001](docs/adr/0001-language-framework.md)).

**Planned:** PostgreSQL, OpenTelemetry, and optional adapters for the RAG and evaluation projects.

## Roadmap

| | Milestone | State |
|---|---|---|
| **M1** | Typed state, contracts, trust boundaries, budgets, ADRs and benchmark protocol | Written, except the benchmark protocol for real models. The ADRs are still marked Proposed |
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

This runs all three strategies and rewrites the [comparison](docs/evals/single-vs-staged.md). If nothing changed, the file stays the same. In the simulation:

| | Single pass | Single pass + verifier | Staged supervisor |
|---|---|---|---|
| Published claims | 11 | 6 | 8 |
| Unsupported claims published | 5 | 0 | 0 |
| Claims withheld | 0 | 5 | 1 |
| Model calls | 4 | 4 | 6 |

The verifier removes the unsupported claims, and it does that for a single pass too. The zeros are guaranteed, because the table applies the same rule the verifier does. The supervisor publishes two more claims only because its second round is scripted to repair the first. None of this shows that more agents are better.

## Repository map

| Read | Why |
|---|---|
| [`src/fdai_research/`](src/fdai_research/) and [`tests/`](tests/) | The supervisor, the verifier and their tests |
| [`fixtures/`](fixtures/) | The synthetic tasks, sources and scripted drafts |
| [Comparison](docs/evals/single-vs-staged.md) | The full simulated result, its assumptions and its limits |
| [Solution overview](docs/architecture/solution-overview.md) | Goal, components, data flow and boundaries |
| [Architecture decisions](docs/adr/) | Proposed decisions on language, persistence, deployment, observability and contracts |
| Contracts | [`claim.schema.json`](contracts/claim.schema.json) and [`openapi.yaml`](contracts/openapi.yaml), a proposal |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| [Local development](docs/runbooks/local-development.md) | How to run the slice, and its limits |
| [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md) | How to propose changes and report issues |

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

The code and documentation are released under the [MIT License](LICENSE).

The artwork is not. The portrait (`assets/readme/avatar.png`, and where it appears in the two hero banners) and the picture of the dogs (`assets/readme/obie-and-yuki.jpg`) are all rights reserved, so please leave them out of anything you reuse.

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

<p align="center">
  <img src="assets/readme/obie-and-yuki.jpg" width="420" alt="Watercolour: Yuki, cream with red speckles, sorts real bones from fakes in two baskets while Obie, black and tan, digs up another.">
  <br><sub>Obie digs up the claims. Yuki keeps the ones that hold up. Illustration AI-generated with Gemini.</sub>
</p>

<p align="center"><a href="https://github.com/marmigrace"><img src="assets/readme/avatar.png" height="120" alt="Marmi's avatar, a marker caricature"></a><br><sub>Built by <a href="https://github.com/marmigrace">Marmi</a>: AI does the heavy lifting, plain code says pass or fail, and a person signs off.</sub></p>
