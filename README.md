# Autonomous Research Analyst

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Core](https://img.shields.io/badge/core-stdlib--only-success)
![FastAPI](https://img.shields.io/badge/FastAPI-optional%20extra-009688)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![Tests](https://img.shields.io/badge/tests-32%20offline-green)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

**A research agent that would rather report a gap than invent a finding.** It plans sub-questions, collects credibility-scored sources, extracts claims, and publishes a claim only if its cited source actually supports it — including every number, verbatim. Contradictions between sources are surfaced, not smoothed over. The whole core runs offline with no API keys and no third-party packages.

![Pipeline](assets/pipeline.svg)

## Why

Research agents that hallucinate citations destroy trust faster than no agent at all. Most demos optimise for fluent, complete-looking reports. This one optimises for the opposite contract:

- **Fabricated claims are rejected, not published** — wrong source, unsupported wording, or a number the source never said (42% → 99%) all fail the gate.
- **Gaps are first-class output.** An unknown topic returns zero verified claims and an explicit gap list. Silence is honest; padding is not.
- **Contradictions are shown with both sides cited**, for a human to adjudicate.
- **Every score explains itself** — credibility points, support scores, coverage metrics are computed and printed, never asserted.

## Feature matrix

| Capability | Implementation | Notes |
|---|---|---|
| Planner | `planner.plan` — overview / risks / practices / evidence aspects | Deterministic, inspectable |
| Replanning | `planner.replan` on empty sections, contradictions, low-credibility evidence | Bounded by `max_replans`; consolidated refocus step, no duplicate questions |
| Source collection | `Collector` protocol + offline `CorpusCollector` | Seam for a web/search collector; topic-overlap required so aspect words alone can't pull irrelevant sources |
| Source credibility | Type base ± author / https / age / length | Every point explained in `credibility_reasons`; optional `min_credibility` filter |
| Claim extraction | Sentence claims, stable hash ids, dedupe | A claim is published in one section only — no padding by repetition |
| Citation verification | Token support vs the **cited** source + exact-number check | Hard gate, threshold configurable (default 0.6) |
| Contradiction detection | Negation / numeric / direction conflicts across sources | Requires high claim overlap first |
| Claim graph | cites / supports / contradicts edges + corroboration stats | Single-source claims counted explicitly |
| Coverage metrics | Section coverage, citation coverage, rejection rate, source utilisation, avg support/credibility | In every report, JSON and Markdown |
| Export | Cited Markdown + full JSON | CLI `--format`, `--out` |
| Persistence | `Repository` protocol: in-memory + SQLite | Reports and sources; Postgres-ready seam |
| Interfaces | CLI, Python API, optional FastAPI app, Docker | Core is stdlib-only; FastAPI is an extra |
| Benchmark | Hand-labelled claim/pair sets + 5-topic run | Measured at runtime; see below |

## Architecture

```mermaid
flowchart LR
  T[Topic] --> P[Planner]
  P --> C[Collector<br/>relevance × credibility]
  C --> X[Claim extraction]
  X --> V{Verification gate}
  V -->|verified| G[Claim graph + contradictions]
  V -->|unsupported| R[Rejected + logged]
  G --> E[Cited report<br/>Markdown + JSON]
  G -. gaps / contradictions .-> P
  E --> DB[(In-memory / SQLite)]
```

```mermaid
sequenceDiagram
  participant U as User / CLI / API
  participant S as ResearchService
  participant P as Planner
  participant C as Collector
  participant V as Verifier
  U->>S: research(topic)
  S->>P: plan(topic) — 4 aspect sub-questions
  loop each sub-question
    S->>C: collect(question, required_terms=topic tokens)
    C-->>S: credibility-scored sources
    S->>V: verify each extracted claim vs its cited source
    V-->>S: verified claims / rejections with reasons
  end
  S->>S: contradictions + claim graph + coverage metrics
  alt gaps, contradictions, or low credibility
    S->>P: replan(...) — bounded rounds
    P-->>S: refocus / resolution steps, then loop again
  end
  S-->>U: ResearchReport (persisted, exportable)
```

Layering, decisions and failure behaviour: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · Full API: [docs/API.md](docs/API.md)

## Quickstart

No installs needed for the core (Python 3.11+):

```bash
PYTHONPATH=src python -m research_analyst demo
PYTHONPATH=src python -m research_analyst research "citation verification"
PYTHONPATH=src python -m research_analyst benchmark
make test        # 32 offline tests
```

Persist to SQLite and export:

```bash
PYTHONPATH=src python -m research_analyst --db research.db seed
PYTHONPATH=src python -m research_analyst --db research.db research "agent cost management" --format json --out report.json
PYTHONPATH=src python -m research_analyst --db research.db list
```

Python API:

```python
from research_analyst import ResearchService
from research_analyst.export import to_markdown

report = ResearchService().research("citation verification")
print(report.metrics.to_dict())
print(report.contradictions)   # peer-reviewed 42% claim vs forum denial — both cited
print(to_markdown(report))
```

Optional HTTP API / Docker:

```bash
pip install -r requirements.txt
PYTHONPATH=src RA_DB_PATH=research.db uvicorn app.main:app --port 8000
# or: make docker
curl -X POST localhost:8000/research -H 'Content-Type: application/json' \
  -d '{"topic":"citation verification"}'
```

## Demo output (abridged, real run)

```markdown
# Research brief: agent evaluation and citation verification

_12 verified claims · 0 rejected · section coverage 60% · citation coverage 100%_

## What are the key concepts behind agent evaluation and citation verification?
- Citation verification reduced fabricated references by 42 percent in the studied agent system. [src-4] _(support 1.00)_
- Latency and cost tracking are core observability signals for agent evaluation. [src-1] _(support 1.00)_
...
## Open gaps
- No verified findings for: What evidence, evaluation results or studies exist for ...?
```

And the gate, from `examples/verify_a_claim.py`:

```text
{'verified': True,  'support': 1.0, 'reason': 'token support against cited source'}   # "...by 42 percent..."
{'verified': False, 'support': 0.3, 'reason': "number(s) ['99'] not in cited source"} # "...by 99 percent..."
```

## Benchmark — honest results

`make benchmark`, measured on this machine against the 12-source synthetic seed corpus. The labelled sets are small and hand-written; this measures the lexical verifier, **not** open-web research quality.

| Measure | Result |
|---|---|
| Labelled claims | 12 (7 supported, 5 fabricated) |
| Fabricated-claim rejection | 5/5 |
| Supported-claim acceptance | 7/7 |
| Contradiction pairs correct | 4/4 |
| Mean section coverage, 5 topics | 0.397 |
| Runtime, 5 topics | ~0.014 s |

| Topic | Verified | Coverage | Contradictions | Avg credibility | Replans |
|---|---:|---:|---:|---:|---:|
| agent evaluation | 11 | 0.600 | 0 | 0.787 | 1 |
| citation verification | 5 | 0.286 | 1 | 0.545 | 1 |
| RAG grounding | 5 | 0.400 | 0 | 0.710 | 1 |
| prompt injection risks | 3 | 0.200 | 0 | 0.890 | 1 |
| agent cost management | 10 | 0.500 | 1 | 0.742 | 1 |

Coverage is deliberately not gamed: claims publish in one section only, empty sections stay empty, and replanning adds sections that must earn their findings. Low coverage on a 12-source corpus is the truthful number; a real collector is what raises it. Note `citation verification` avg credibility 0.545 — the contradicting forum post is included and labelled, not hidden (set `RA_MIN_CREDIBILITY=0.6` to filter it out).

## API at a glance

| Interface | Entry points |
|---|---|
| CLI | `demo · research · benchmark · seed · list · show · export · sources` (exit 0/2/3) |
| Python | `ResearchService.research()` → `ResearchReport`; `verify_claim`, `detect_contradictions`, `score_source`, `build_claim_graph` |
| HTTP | `GET /health · POST /research · GET /reports[/{id}] · GET /sources · POST /seed · GET /benchmark` |
| Config | `Config(...)` or `RA_SUPPORT_THRESHOLD / RA_TOP_K_SOURCES / RA_MAX_REPLANS / RA_MIN_CREDIBILITY / RA_DB_PATH / RA_LOG_LEVEL` |

Details: [docs/API.md](docs/API.md)

## Design decisions

- **Hard gate over soft scores.** Below-threshold claims cannot reach the report; there is no "mostly verified" section.
- **Lexical grounding, labelled as such.** Deterministic and offline, but not semantic entailment — paraphrases can be rejected, word-reuse can pass. `support_score` is the single seam where an NLI/LLM judge would slot in.
- **Credibility annotates before it censors.** Transparent heuristics with reasons; filtering is opt-in.
- **Stdlib-only core.** Tests/demo/benchmark need no installs, keys or network; FastAPI is an optional extra.
- **v0.1 compatibility.** `research_analyst.core.ResearchAnalyst / plan / verify_claim / DEMO_CORPUS` still work over the new layers.

## Security & evaluation notes

- Seed corpus texts are synthetic, on `example.org` placeholders — mechanics demo, not real findings.
- A production web collector must treat fetched pages as untrusted (prompt-injection screening before any LLM synthesis), respect robots/ToS, and store provenance per source.
- Before changing thresholds, grow the labelled sets in `benchmark.py` and watch rejection **and** acceptance together.

## Project structure

```text
src/research_analyst/  models · errors · config · planner · collector · corpus
                       scoring · verification · graph · services · export
                       persistence · benchmark · cli · core (v0.1 facade)
app/main.py            optional FastAPI adapter
tests/                 32 offline unittest tests
examples/              demo · verify_a_claim · sqlite_persistence
docs/                  ARCHITECTURE.md · API.md
assets/pipeline.svg    Makefile · Dockerfile · .github/workflows/ci.yml
```

## Roadmap

- Web/search collector with provenance + injection screening, behind the same gate
- NLI/LLM entailment judge as an alternative `support_score`, benchmarked against the lexical one
- LLM synthesis that may only cite already-verified claims
- PDF export, scheduled briefs, report diffing over time

---

Built by [Rishi Jaishankar Jayapriya](https://github.com/rishijaishankarjayapriya) — AI/ML Engineer (GenAI, LangChain/LangGraph, RAG, FastAPI). Original portfolio project, built independently.
