"""Source collector seam. The offline corpus collector ranks by relevance
blended with credibility; a web/search collector implements the same
collect(query, top_k) -> list[Source] contract in production."""
from __future__ import annotations

from typing import Protocol

from .corpus import seed_sources
from .models import Source
from .scoring import relevance, score_source, tokens


class Collector(Protocol):
    def collect(self, query: str, top_k: int = 3,
                required_terms: set[str] | None = None) -> list[Source]: ...


class CorpusCollector:
    """Ranks a fixed corpus. Score = 0.75*relevance + 0.25*credibility, so a
    relevant forum post can still surface — but loses ties to better sources,
    and its credibility is shown in the report either way."""

    def __init__(self, corpus: list[Source | dict] | None = None,
                 min_credibility: float = 0.0):
        raw = corpus if corpus is not None else seed_sources()
        self.corpus = [score_source(s if isinstance(s, Source) else Source.from_dict(s))
                       for s in raw]
        self.min_credibility = min_credibility

    def collect(self, query: str, top_k: int = 3,
                required_terms: set[str] | None = None) -> list[Source]:
        scored = []
        for src in self.corpus:
            rel = relevance(query, src)
            # Aspect words alone ("risks", "evidence") must not pull in sources
            # that never mention the topic itself.
            if required_terms and not (required_terms & tokens(src.title + " " + src.text)):
                continue
            if rel <= 0 or (src.credibility or 0) < self.min_credibility:
                continue
            scored.append((0.75 * rel + 0.25 * (src.credibility or 0), src))
        scored.sort(key=lambda p: p[0], reverse=True)
        return [s for _, s in scored[:top_k]]


# Back-compat name from v0.1
SourceCollector = CorpusCollector
