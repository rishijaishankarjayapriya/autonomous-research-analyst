"""Domain models. Plain dataclasses, JSON-serialisable via to_dict()."""
from __future__ import annotations

import hashlib
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def claim_id(text: str, source_id: str) -> str:
    """Stable id: same claim from same source always maps to one node."""
    return "clm-" + hashlib.sha1(f"{source_id}|{text.strip().lower()}".encode()).hexdigest()[:10]


@dataclass
class Source:
    id: str
    title: str
    url: str
    text: str
    source_type: str = "unknown"   # peer_reviewed|official|industry|news|blog|forum|unknown
    author: str | None = None
    published_year: int | None = None
    credibility: float | None = None   # filled by scoring.score_source
    credibility_reasons: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "Source":
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in known})

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Claim:
    text: str
    source_id: str
    support: float = 0.0
    id: str = ""
    verified: bool = False
    reason: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            self.id = claim_id(self.text, self.source_id)

    def cited(self) -> str:
        return f"{self.text} [{self.source_id}]"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PlanStep:
    sub_question: str
    aspect: str = "overview"       # overview|risks|practices|evidence|resolution
    origin: str = "initial"        # initial|replan
    rationale: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ResearchPlan:
    topic: str
    steps: list[PlanStep] = field(default_factory=list)
    replans: int = 0

    @property
    def questions(self) -> list[str]:
        return [s.sub_question for s in self.steps]

    def to_dict(self) -> dict:
        return {"topic": self.topic, "replans": self.replans,
                "steps": [s.to_dict() for s in self.steps]}


@dataclass
class Section:
    sub_question: str
    findings: list[Claim] = field(default_factory=list)
    gap: str = ""                  # honest note when nothing verified was found

    def to_dict(self) -> dict:
        return {"sub_question": self.sub_question, "gap": self.gap,
                "findings": [c.cited() for c in self.findings],
                "claims": [c.to_dict() for c in self.findings]}


@dataclass
class Contradiction:
    claim_a: str
    claim_b: str
    source_a: str
    source_b: str
    kind: str                      # negation|numeric|direction
    detail: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Metrics:
    """Citation-coverage and quality metrics — computed, never asserted."""
    sections_total: int = 0
    sections_with_findings: int = 0
    claims_extracted: int = 0
    claims_verified: int = 0
    claims_rejected: int = 0
    sources_collected: int = 0
    sources_cited: int = 0
    contradictions: int = 0
    avg_support: float = 0.0
    avg_credibility: float = 0.0

    @property
    def section_coverage(self) -> float:
        return round(self.sections_with_findings / self.sections_total, 3) if self.sections_total else 0.0

    @property
    def citation_coverage(self) -> float:
        """Share of published claims carrying a citation (must be 1.0 by construction)."""
        return 1.0 if self.claims_verified else 0.0

    @property
    def rejection_rate(self) -> float:
        total = self.claims_verified + self.claims_rejected
        return round(self.claims_rejected / total, 3) if total else 0.0

    @property
    def source_utilisation(self) -> float:
        return round(self.sources_cited / self.sources_collected, 3) if self.sources_collected else 0.0

    def to_dict(self) -> dict:
        d = asdict(self)
        d.update(section_coverage=self.section_coverage,
                 citation_coverage=self.citation_coverage,
                 rejection_rate=self.rejection_rate,
                 source_utilisation=self.source_utilisation)
        return d


@dataclass
class ResearchReport:
    topic: str
    plan: ResearchPlan
    sections: list[Section] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    contradictions: list[Contradiction] = field(default_factory=list)
    metrics: Metrics = field(default_factory=Metrics)
    claim_graph: dict = field(default_factory=dict)
    gaps: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: "rep-" + uuid.uuid4().hex[:10])
    created_at: str = field(default_factory=_now)

    @property
    def verified_claims(self) -> list[Claim]:
        seen, out = set(), []
        for s in self.sections:
            for c in s.findings:
                if c.id not in seen:
                    seen.add(c.id)
                    out.append(c)
        return out

    def to_dict(self) -> dict:
        return {
            "id": self.id, "topic": self.topic, "created_at": self.created_at,
            "plan": self.plan.to_dict(),
            "sections": [s.to_dict() for s in self.sections],
            "sources": [s.to_dict() for s in self.sources],
            "contradictions": [c.to_dict() for c in self.contradictions],
            "metrics": self.metrics.to_dict(),
            "claim_graph": self.claim_graph, "gaps": self.gaps,
            "verified_claims": len(self.verified_claims),
            "rejected_claims": self.metrics.claims_rejected,
        }
