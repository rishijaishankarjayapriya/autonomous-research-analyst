"""FastAPI adapter over ResearchService. The core package is stdlib-only;
FastAPI is needed only to serve HTTP. Run: PYTHONPATH=src uvicorn app.main:app
Persistence: set RA_DB_PATH=/path/to.db for SQLite, else in-memory."""
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from research_analyst import __version__
from research_analyst.benchmark import run_benchmark
from research_analyst.config import Config
from research_analyst.errors import NotFoundError, ValidationError
from research_analyst.export import to_markdown
from research_analyst.services import ResearchService

app = FastAPI(title="Autonomous Research Analyst", version=__version__)
service = ResearchService(config=Config.from_env())


class ResearchIn(BaseModel):
    topic: str = Field(min_length=1, max_length=300)


@app.get("/health")
def health():
    return {"status": "ok", "version": __version__,
            "persistence": "sqlite" if os.environ.get("RA_DB_PATH") else "in-memory"}


@app.post("/research")
def research(body: ResearchIn):
    try:
        report = service.research(body.topic)
    except ValidationError as exc:
        raise HTTPException(400, str(exc))
    data = report.to_dict()
    data["report_markdown"] = to_markdown(report)
    return data


@app.get("/reports")
def list_reports():
    return {"reports": service.repository.list_reports()}


@app.get("/reports/{report_id}")
def get_report(report_id: str):
    try:
        return service.repository.get_report_dict(report_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc))


@app.get("/sources")
def list_sources():
    return {"sources": [s.to_dict() for s in service.repository.list_sources()]}


@app.post("/seed")
def seed():
    return {"seeded": service.seed()}


@app.get("/benchmark")
def benchmark():
    return run_benchmark()
