"""ResearchService: plan -> collect -> extract -> verify (hard gate) ->
contradictions + claim graph -> replan on gaps -> cited report -> persist."""
from __future__ import annotations

import logging

from .collector import Collector, CorpusCollector
from .config import Config
from .errors import ValidationError
from .export import to_json, to_markdown
from .graph import build_claim_graph
from .models import Metrics, ResearchReport, Section, Source
from .persistence import Repository, make_repository
from .planner import plan as make_plan
from .planner import replan
from .scoring import relevance as _claim_relevance
from .scoring import tokens as _tokens
from .verification import detect_contradictions, extract_claims, verify_claim

logger = logging.getLogger("research_analyst.services")


class ResearchService:
    def __init__(self, collector: Collector | None = None,
                 repository: Repository | None = None,
                 config: Config | None = None):
        self.config = config or Config()
        self.collector = collector or CorpusCollector(
            min_credibility=self.config.min_credibility)
        self.repository = repository or make_repository(self.config.db_path)

    # -- one pass over a set of plan steps ---------------------------------
    def _run_steps(self, steps, topic: str, collected: dict[str, Source],
                   seen_claim_ids: set[str]) -> tuple[list[Section], int, int, int]:
        sections, extracted, verified_n, rejected = [], 0, 0, 0
        for step in steps:
            try:
                sources = self.collector.collect(
                    step.sub_question, top_k=self.config.top_k_sources,
                    required_terms=_tokens(topic))
            except TypeError:  # third-party collector without required_terms
                sources = self.collector.collect(step.sub_question,
                                                 top_k=self.config.top_k_sources)
            for s in sources:
                collected[s.id] = s
            # Verify every candidate; publish the most relevant ones here.
            # Unpublished verified claims stay available for later sections,
            # so one section cannot starve the rest of the report.
            candidates = []
            for src in sources:
                for claim in extract_claims(src):
                    if claim.id in seen_claim_ids:
                        continue
                    extracted += 1
                    result = verify_claim(claim, sources,
                                          threshold=self.config.support_threshold)
                    if result["verified"]:
                        candidates.append(claim)
                    else:
                        seen_claim_ids.add(claim.id)
                        rejected += 1
                        logger.info("rejected claim %s: %s", claim.id, result["reason"])
            candidates.sort(key=lambda c: _claim_relevance(step.sub_question,
                                               Source(id=c.source_id, title="", url="", text=c.text)),
                            reverse=True)
            findings = candidates[:self.config.max_claims_per_section]
            for c in findings:
                seen_claim_ids.add(c.id)
            verified_n += len(findings)
            extracted -= (len(candidates) - len(findings))  # unpublished: not yet counted
            gap = "" if findings else "Corpus returned no claim passing verification for this sub-question."
            sections.append(Section(step.sub_question, findings, gap))
        return sections, extracted, verified_n, rejected

    def research(self, topic: str, *, persist: bool = True) -> ResearchReport:
        if not topic or not topic.strip():
            raise ValidationError("topic must not be empty")
        topic = topic.strip()
        research_plan = make_plan(topic)
        collected: dict[str, Source] = {}
        seen: set[str] = set()
        sections, extracted, verified_n, rejected = self._run_steps(
            research_plan.steps, topic, collected, seen)

        # Replanning loop: react to gaps, bounded by config.max_replans.
        for _ in range(self.config.max_replans):
            empty = [s.sub_question for s in sections if not s.findings]
            claims_so_far = [c for s in sections for c in s.findings]
            contradictions = detect_contradictions(claims_so_far)
            creds = [s.credibility or 0 for s in collected.values()]
            low_cred = bool(creds) and (sum(creds) / len(creds)) < 0.55
            new_steps = replan(research_plan, empty_sections=empty,
                               contradictions=len(contradictions),
                               low_credibility=low_cred)
            if not new_steps:
                break
            logger.info("replanning: %d new step(s) for %r", len(new_steps), topic)
            more, ex, ve, re_ = self._run_steps(new_steps, topic, collected, seen)
            sections += more
            extracted += ex
            verified_n += ve
            rejected += re_

        report = ResearchReport(topic=topic, plan=research_plan, sections=sections,
                                sources=sorted(collected.values(), key=lambda s: s.id))
        claims = report.verified_claims
        report.contradictions = detect_contradictions(claims)
        report.claim_graph = build_claim_graph(claims, report.sources, report.contradictions)
        cited_ids = {c.source_id for c in claims}
        creds = [s.credibility or 0 for s in report.sources]
        report.metrics = Metrics(
            sections_total=len(sections),
            sections_with_findings=sum(1 for s in sections if s.findings),
            claims_extracted=extracted, claims_verified=len(claims),
            claims_rejected=rejected,
            sources_collected=len(report.sources), sources_cited=len(cited_ids),
            contradictions=len(report.contradictions),
            avg_support=round(sum(c.support for c in claims) / len(claims), 3) if claims else 0.0,
            avg_credibility=round(sum(creds) / len(creds), 3) if creds else 0.0)
        report.gaps = [f"No verified findings for: {s.sub_question}"
                       for s in sections if not s.findings]
        if report.contradictions:
            report.gaps.append(f"{len(report.contradictions)} contradiction(s) need human adjudication.")
        if persist:
            for s in report.sources:
                self.repository.save_source(s)
            self.repository.save_report(report)
        logger.info("report %s topic=%r verified=%d rejected=%d coverage=%.2f",
                    report.id, topic, len(claims), rejected,
                    report.metrics.section_coverage)
        return report

    # -- convenience --------------------------------------------------------
    def research_dict(self, topic: str) -> dict:
        report = self.research(topic)
        d = report.to_dict()
        d["report_markdown"] = to_markdown(report)
        d["report_json"] = to_json(report)
        # v0.1-shaped aliases
        d["plan_questions"] = report.plan.questions
        return d

    def seed(self) -> int:
        from .corpus import seed_sources
        from .scoring import score_source
        sources = [score_source(s) for s in seed_sources()]
        for s in sources:
            self.repository.save_source(s)
        return len(sources)
