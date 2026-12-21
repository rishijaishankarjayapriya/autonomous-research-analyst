# API

## Python

```python
from research_analyst import ResearchService, Config
from research_analyst.export import to_markdown, to_json
from research_analyst.persistence import SQLiteRepository

service = ResearchService(repository=SQLiteRepository("research.db"),
                          config=Config(support_threshold=0.6, max_replans=1))
report = service.research("citation verification")   # -> ResearchReport
print(report.metrics.to_dict())       # coverage, rejection rate, credibility...
print(report.contradictions)          # list[Contradiction]
print(report.claim_graph["stats"])    # cites/supports/contradicts edges
print(to_markdown(report)); print(to_json(report))
```

| Symbol | Purpose |
|---|---|
| `ResearchService(collector, repository, config)` | Orchestrator; all three collaborators injectable |
| `service.research(topic, persist=True)` | Full pipeline → `ResearchReport` |
| `service.research_dict(topic)` | Dict incl. `report_markdown` / `report_json` |
| `service.seed()` | Load the 12-source seed corpus into the repository |
| `planner.plan(topic)` / `planner.replan(plan, empty_sections, contradictions, low_credibility)` | Planning + gap-driven replanning |
| `verification.verify_claim(claim, sources, threshold=0.6)` | Hard gate; stamps `claim.support/verified/reason` |
| `verification.detect_contradictions(claims)` | Negation / numeric / direction conflicts across sources |
| `scoring.score_source(source)` | Credibility in [0,1] with `credibility_reasons` |
| `graph.build_claim_graph(claims, sources, contradictions)` | Nodes/edges + corroboration stats |
| `persistence.InMemoryRepository` / `SQLiteRepository(path)` | Same `Repository` protocol |
| `benchmark.run_benchmark()` | Honest offline benchmark dict |
| `core.ResearchAnalyst` | v0.1 compatibility facade |

Config via dataclass or `RA_*` env: `RA_SUPPORT_THRESHOLD`, `RA_TOP_K_SOURCES`,
`RA_MAX_REPLANS`, `RA_MIN_CREDIBILITY`, `RA_DB_PATH`, `RA_LOG_LEVEL`.

## CLI

```bash
PYTHONPATH=src python -m research_analyst demo
PYTHONPATH=src python -m research_analyst research "agent cost management" --format json --out report.json
PYTHONPATH=src python -m research_analyst benchmark
PYTHONPATH=src python -m research_analyst --db research.db seed
PYTHONPATH=src python -m research_analyst --db research.db list
PYTHONPATH=src python -m research_analyst --db research.db show <report-id>
PYTHONPATH=src python -m research_analyst --db research.db export <report-id> --format markdown --out report.md
PYTHONPATH=src python -m research_analyst --db research.db sources
```

Exit codes: `0` ok · `2` validation/config error · `3` not found.

## HTTP (optional FastAPI extra)

```bash
pip install -r requirements.txt
PYTHONPATH=src RA_DB_PATH=research.db uvicorn app.main:app --port 8000
```

| Method | Path | Body / notes |
|---|---|---|
| GET | `/health` | status, version, persistence mode |
| POST | `/research` | `{"topic": "..."}` → full report dict + `report_markdown` |
| GET | `/reports` | persisted report summaries |
| GET | `/reports/{id}` | one persisted report (404 if missing) |
| GET | `/sources` | persisted sources with credibility + reasons |
| POST | `/seed` | load seed corpus |
| GET | `/benchmark` | benchmark dict (measured at request time) |
