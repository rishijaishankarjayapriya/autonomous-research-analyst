"""Source credibility + relevance scoring. Transparent heuristics with reasons —
not a truth oracle. Every point is explained so a reader can disagree."""
from __future__ import annotations

import re
from datetime import date

from .models import Source

STOPWORDS = set("the a an and or of to in for on with by is are was were be been it its this that "
                "as at from into than then so such can could should would may might do does did "
                "have has had not no what which who when where why how does say says exist".split())

TYPE_BASE = {"peer_reviewed": 0.90, "official": 0.85, "industry": 0.72, "news": 0.65,
             "blog": 0.50, "forum": 0.32, "unknown": 0.45}


def tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z][a-z0-9]{2,}", text.lower()) if t not in STOPWORDS}


def numbers(text: str) -> list[str]:
    return re.findall(r"\d+(?:\.\d+)?", text)


def score_source(source: Source, *, current_year: int | None = None) -> Source:
    """Attach credibility in [0,1] plus human-readable reasons. Mutates + returns."""
    year = current_year or date.today().year
    score = TYPE_BASE.get(source.source_type, TYPE_BASE["unknown"])
    reasons = [f"type={source.source_type} base {score:.2f}"]
    if source.author:
        score += 0.04
        reasons.append("named author +0.04")
    else:
        reasons.append("no named author +0.00")
    if source.url.startswith("https://"):
        score += 0.02
        reasons.append("https +0.02")
    else:
        score -= 0.03
        reasons.append("not https -0.03")
    if source.published_year:
        age = max(0, year - source.published_year)
        penalty = min(0.15, age * 0.02)
        score -= penalty
        reasons.append(f"age {age}y -{penalty:.2f}")
    else:
        score -= 0.03
        reasons.append("no publication year -0.03")
    if len(source.text) < 120:
        score -= 0.04
        reasons.append("very short text -0.04")
    source.credibility = round(max(0.0, min(1.0, score)), 3)
    source.credibility_reasons = reasons
    return source


def relevance(query: str, source: Source) -> float:
    """Token overlap of query against title+text, title weighted double."""
    q = tokens(query)
    if not q:
        return 0.0
    title_hits = len(q & tokens(source.title))
    body_hits = len(q & tokens(source.text))
    return round((2 * title_hits + body_hits) / (2 * len(q)), 4)
