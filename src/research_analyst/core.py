"""Back-compat facade (v0.1 API) over the layered package.

New code should import from the specific modules / ResearchService.
"""
from __future__ import annotations

from .collector import CorpusCollector, SourceCollector
from .corpus import DEMO_CORPUS, SEED_CORPUS
from .models import Claim, Source
from .planner import plan_questions
from .services import ResearchService
from .verification import extract_claims, verify_claim

__all__ = ["Claim", "Source", "SourceCollector", "CorpusCollector", "DEMO_CORPUS",
           "SEED_CORPUS", "plan", "extract_claims", "verify_claim", "ResearchAnalyst"]


def plan(topic: str) -> list[str]:
    return plan_questions(topic)


class ResearchAnalyst:
    """v0.1 entry point: research(topic) -> dict with report_markdown etc."""

    def __init__(self, collector=None, repository=None, config=None):
        self.service = ResearchService(collector=collector, repository=repository,
                                       config=config)

    def research(self, topic: str) -> dict:
        d = self.service.research_dict(topic)
        d["plan"] = d["plan_questions"]  # v0.1: plan was a list of questions
        return d
