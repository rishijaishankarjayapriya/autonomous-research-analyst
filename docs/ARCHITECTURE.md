# Architecture

## Pipeline

```mermaid
flowchart LR
  T[Topic] --> P[Planner<br/>overview · risks · practices · evidence]
  P --> C[Collector<br/>relevance × credibility]
  C --> X[Claim extraction<br/>dedupe by stable id]
  X --> V{Verification gate<br/>token support + exact numbers}
  V -->|verified| G[Claim graph<br/>cites · supports · contradicts]
  V -->|unsupported| R[Rejected + logged]
  G --> E[Export<br/>Markdown + JSON with citations]
  G -. gaps / contradictions / low credibility .-> P
  E --> DB[(Repository<br/>in-memory or SQLite)]
```

## Layers

| Layer | Modules | Responsibility |
|---|---|---|
| Domain | `models.py`, `errors.py` | `Source`, `Claim`, `ResearchPlan`, `Section`, `Contradiction`, `Metrics`, `ResearchReport`; typed errors with stable codes |
| Planning | `planner.py` | Aspect decomposition; `replan()` reacts to empty sections, contradictions, low-credibility evidence — one consolidated refocus step, never a duplicate question |
| Collection | `collector.py`, `corpus.py`, `scoring.py` | `Collector` protocol; offline `CorpusCollector` over a 12-source seed corpus; credibility heuristics with per-point reasons; topic-overlap requirement so aspect words alone cannot pull irrelevant sources |
| Verification | `verification.py`, `graph.py` | Sentence claim extraction; support = content-token containment in the *cited* source; any number in the claim must appear verbatim in the source; contradiction detection (negation / numeric / direction) across sources; claim graph with corroboration stats |
| Service | `services.py`, `export.py`, `benchmark.py` | Orchestration + bounded replanning loop, coverage metrics, Markdown/JSON export, honest offline benchmark |
| Adapters | `cli.py`, `app/main.py`, `persistence.py` | CLI (exit codes 0/2/3), optional FastAPI app, `Repository` protocol with in-memory + SQLite implementations |
| Compat | `core.py` | v0.1 API (`ResearchAnalyst`, `plan`, `verify_claim`, `DEMO_CORPUS`) over the layered package |

## Key decisions

1. **Verification is a hard gate, not a score shown to the reader.** A claim below the support threshold (default 0.6) or carrying a number absent from its cited source is rejected and logged; it cannot reach the report.
2. **Lexical grounding, honestly labelled.** Token containment is cheap, deterministic and offline, but it is not semantic entailment: a paraphrase with new vocabulary can be rejected, and a claim reusing source words in a misleading arrangement can pass. The benchmark measures exactly this verifier on labelled sets; an NLI/LLM judge can replace `support_score` behind the same interface.
3. **Claims belong to one section.** A claim is published in the first section that surfaces it (capped per section, most relevant first); later sections must bring new evidence or report an honest gap. No padding by repetition — section coverage therefore stays meaningful.
4. **Credibility is a transparent heuristic.** Source-type base ± author/https/age/length, every point explained in `credibility_reasons`. It ranks and annotates; by default it does not censor (`RA_MIN_CREDIBILITY` can make it a filter).
5. **Stdlib-only core.** Tests, demo, CLI and benchmark run with no installs, keys or network. FastAPI is an optional extra for HTTP only.
6. **Persistence behind a protocol.** SQLite stores JSON payloads + indexed id/topic/created columns. Postgres/remote stores implement the same six methods; services never see SQL.

## Failure behaviour

- Empty topic → `ValidationError` (also a `ValueError` for v0.1 callers); CLI exit 2, API 400.
- Unknown topic → a report with zero verified claims and explicit gaps. The system never fills silence with fabrication.
- Missing report/source → `NotFoundError`; CLI exit 3, API 404.
- Invalid config/env → `ConfigError` at startup, not mid-run.
- Contradictions are surfaced for human adjudication, never silently resolved by picking a winner.

## Security / evaluation notes

- Seed corpus texts are synthetic and hosted on `example.org` placeholders; they demonstrate mechanics, not real-world findings.
- A production web collector must treat fetched pages as untrusted input (prompt-injection screening before any LLM synthesis), respect robots/ToS, and store provenance (URL, fetch time, hash) per source.
- Evaluation: hand-labelled claim/pair sets in `benchmark.py`; extend them before trusting threshold changes. Track fabricated-rejection and supported-acceptance together — optimising one alone games the gate.
