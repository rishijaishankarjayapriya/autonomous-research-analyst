"""Report export: Markdown (human, cited) and JSON (machine, complete)."""
from __future__ import annotations

import json

from .models import ResearchReport


def to_json(report: ResearchReport, indent: int = 2) -> str:
    return json.dumps(report.to_dict(), indent=indent, ensure_ascii=False)


def to_markdown(report: ResearchReport) -> str:
    m = report.metrics
    lines = [f"# Research brief: {report.topic}", "",
             f"_Report {report.id} · {report.created_at} · "
             f"{m.claims_verified} verified claims · {m.claims_rejected} rejected · "
             f"section coverage {m.section_coverage:.0%} · "
             f"citation coverage {m.citation_coverage:.0%}_", ""]
    for sec in report.sections:
        lines.append(f"## {sec.sub_question}")
        if sec.findings:
            lines += [f"- {c.cited()} _(support {c.support:.2f})_" for c in sec.findings]
        else:
            lines.append(f"- _No verified findings. {sec.gap}_")
        lines.append("")
    if report.contradictions:
        lines += ["## Contradictions found", ""]
        for con in report.contradictions:
            lines.append(f"- **{con.kind}** [{con.source_a}] vs [{con.source_b}]: {con.detail}")
            lines.append(f"  - \"{con.claim_a}\"")
            lines.append(f"  - \"{con.claim_b}\"")
        lines.append("")
    if report.gaps:
        lines += ["## Open gaps", ""] + [f"- {g}" for g in report.gaps] + [""]
    lines.append("## Sources")
    for s in report.sources:
        cred = f"{s.credibility:.2f}" if s.credibility is not None else "n/a"
        lines.append(f"- [{s.id}] {s.title} — {s.url} "
                     f"_(type: {s.source_type}, credibility: {cred})_")
    lines += ["", "## Metrics", "",
              f"- Claims extracted/verified/rejected: {m.claims_extracted}/"
              f"{m.claims_verified}/{m.claims_rejected} (rejection rate {m.rejection_rate:.0%})",
              f"- Average support: {m.avg_support:.2f} · average source credibility: {m.avg_credibility:.2f}",
              f"- Sources collected/cited: {m.sources_collected}/{m.sources_cited} "
              f"(utilisation {m.source_utilisation:.0%})",
              f"- Claim graph: {report.claim_graph.get('stats', {})}"]
    return "\n".join(lines) + "\n"
