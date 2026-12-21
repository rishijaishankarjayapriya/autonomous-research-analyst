"""Claim graph: claims and sources as nodes; cites / supports / contradicts
as edges. Two claims 'support' each other when they share most content tokens
across different sources (independent corroboration)."""
from __future__ import annotations

from .models import Claim, Contradiction, Source
from .scoring import tokens


def build_claim_graph(claims: list[Claim], sources: list[Source],
                      contradictions: list[Contradiction] | None = None,
                      support_overlap: float = 0.6) -> dict:
    uniq = {c.id: c for c in claims}
    items = list(uniq.values())
    nodes = ([{"id": c.id, "kind": "claim", "label": c.text, "source_id": c.source_id,
               "support": c.support} for c in items]
             + [{"id": s.id, "kind": "source", "label": s.title,
                 "credibility": s.credibility} for s in sources])
    edges = [{"from": c.id, "to": c.source_id, "kind": "cites"} for c in items]

    corroborated: set[str] = set()
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if a.source_id == b.source_id:
                continue
            ta, tb = tokens(a.text), tokens(b.text)
            if ta and tb and len(ta & tb) / min(len(ta), len(tb)) >= support_overlap:
                edges.append({"from": a.id, "to": b.id, "kind": "supports"})
                corroborated.update({a.id, b.id})

    by_text = {c.text: c.id for c in items}
    for con in contradictions or []:
        if con.claim_a in by_text and con.claim_b in by_text:
            edges.append({"from": by_text[con.claim_a], "to": by_text[con.claim_b],
                          "kind": "contradicts", "detail": con.kind})

    orphans = [c.id for c in items if c.id not in corroborated]
    return {"nodes": nodes, "edges": edges,
            "stats": {"claims": len(items), "sources": len(sources),
                      "cites_edges": sum(1 for e in edges if e["kind"] == "cites"),
                      "supports_edges": sum(1 for e in edges if e["kind"] == "supports"),
                      "contradicts_edges": sum(1 for e in edges if e["kind"] == "contradicts"),
                      "corroborated_claims": len(corroborated),
                      "single_source_claims": len(orphans)}}
