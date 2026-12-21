"""Persist reports/sources to SQLite and read them back."""
from research_analyst import ResearchService
from research_analyst.persistence import SQLiteRepository

repo = SQLiteRepository("research.db")
service = ResearchService(repository=repo)
print("seeded", service.seed(), "sources")
report = service.research("citation verification")
print("report", report.id, "contradictions", report.metrics.contradictions)
print("stored reports:", repo.list_reports())
