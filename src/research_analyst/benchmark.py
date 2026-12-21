"""Honest offline benchmark. Small hand-labelled sets, measured at runtime —
the numbers printed are the numbers obtained, on this corpus, today.
It measures the lexical verifier, not research quality in the wild."""
from __future__ import annotations

import time

from .corpus import seed_sources
from .models import Claim
from .scoring import score_source
from .services import ResearchService
from .verification import detect_contradictions, verify_claim

# (claim, cited source, should_verify) — includes wrong-number and
# right-words-wrong-source fabrications.
LABELLED_CLAIMS: list[tuple[str, str, bool]] = [
    ("Golden datasets and regression scoring help teams catch agent quality drops before release.", "src-1", True),
    ("Latency and cost tracking are core observability signals for agent evaluation.", "src-1", True),
    ("Citation verification reduced fabricated references by 42 percent in the studied agent system.", "src-4", True),
    ("Hybrid retrieval combines dense embeddings with keyword search for better recall.", "src-3", True),
    ("Prompt injection attacks try to override system instructions in LLM applications.", "src-2", True),
    ("The moon is made of cheese and agents love it.", "src-1", False),
    ("Citation verification reduced fabricated references by 99 percent in the studied agent system.", "src-4", False),
    ("Golden datasets guarantee zero agent failures in production forever.", "src-1", False),
    ("Vector databases index embeddings for semantic search over document collections.", "src-1", False),  # right words, wrong source
    ("Caching repeated model calls reduced agent inference cost by 85 percent in production.", "src-9", False),
    ("Human approval gates before irreversible actions reduce agent deployment risk.", "src-11", True),
    ("Schema validated tool calls reduce malformed arguments in agent workflows.", "src-12", True),
]

# (claim_a, source_a, claim_b, source_b, is_contradiction)
LABELLED_PAIRS: list[tuple[str, str, str, str, bool]] = [
    ("Citation verification reduced fabricated references by 42 percent in the studied agent system.", "src-4",
     "Citation verification did not reduce fabricated references in my quick agent test.", "src-5", True),
    ("Caching repeated model calls reduced agent inference cost by 30 percent in production.", "src-9",
     "Caching repeated model calls reduced agent inference cost by 5 percent in an independent audit.", "src-10", True),
    ("Golden datasets and regression scoring help teams catch agent quality drops before release.", "src-1",
     "Hybrid retrieval combines dense embeddings with keyword search for better recall.", "src-3", False),
    ("Latency and cost tracking are core observability signals for agent evaluation.", "src-1",
     "Evaluation dashboards track quality latency and cost over time for LLM applications.", "src-7", False),
]

TOPICS = ["agent evaluation", "citation verification", "RAG grounding",
          "prompt injection risks", "agent cost management"]


def run_benchmark() -> dict:
    sources = [score_source(s) for s in seed_sources()]

    tp = fp = tn = fn = 0
    for text, sid, should in LABELLED_CLAIMS:
        got = verify_claim(Claim(text, sid), sources)["verified"]
        if should and got:
            tp += 1
        elif should and not got:
            fn += 1
        elif not should and got:
            fp += 1
        else:
            tn += 1

    pair_hits = 0
    for a, sa, b, sb, expected in LABELLED_PAIRS:
        found = len(detect_contradictions([Claim(a, sa), Claim(b, sb)])) > 0
        pair_hits += int(found == expected)

    service = ResearchService()
    start = time.perf_counter()
    reports = [service.research(t, persist=False) for t in TOPICS]
    elapsed = time.perf_counter() - start

    return {
        "labelled_claims": len(LABELLED_CLAIMS),
        "verification": {
            "true_positive": tp, "false_positive": fp,
            "true_negative": tn, "false_negative": fn,
            "fabricated_rejection_rate": round(tn / (tn + fp), 3) if (tn + fp) else None,
            "supported_acceptance_rate": round(tp / (tp + fn), 3) if (tp + fn) else None,
        },
        "contradiction_pairs": {"labelled": len(LABELLED_PAIRS), "correct": pair_hits},
        "topics": [{
            "topic": r.topic, "verified": r.metrics.claims_verified,
            "rejected": r.metrics.claims_rejected,
            "section_coverage": r.metrics.section_coverage,
            "citation_coverage": r.metrics.citation_coverage,
            "contradictions": r.metrics.contradictions,
            "avg_credibility": r.metrics.avg_credibility,
            "replans": r.plan.replans,
        } for r in reports],
        "mean_section_coverage": round(
            sum(r.metrics.section_coverage for r in reports) / len(reports), 3),
        "runtime_seconds_for_topics": round(elapsed, 3),
        "note": "Lexical verifier on a 12-source synthetic seed corpus; "
                "hand-labelled sets are small. Not a claim about open-web research quality.",
    }


def format_benchmark(result: dict) -> str:
    v = result["verification"]
    lines = ["Benchmark (offline, seed corpus, hand-labelled sets)",
             f"  labelled claims: {result['labelled_claims']} "
             f"(TP={v['true_positive']} FP={v['false_positive']} "
             f"TN={v['true_negative']} FN={v['false_negative']})",
             f"  fabricated-claim rejection rate: {v['fabricated_rejection_rate']}",
             f"  supported-claim acceptance rate: {v['supported_acceptance_rate']}",
             f"  contradiction pairs correct: "
             f"{result['contradiction_pairs']['correct']}/{result['contradiction_pairs']['labelled']}",
             f"  mean section coverage over {len(result['topics'])} topics: "
             f"{result['mean_section_coverage']}",
             f"  runtime for {len(result['topics'])} topics: "
             f"{result['runtime_seconds_for_topics']}s"]
    for t in result["topics"]:
        lines.append(f"    - {t['topic']}: verified={t['verified']} rejected={t['rejected']} "
                     f"coverage={t['section_coverage']} contradictions={t['contradictions']} "
                     f"avg_credibility={t['avg_credibility']} replans={t['replans']}")
    lines.append(f"  note: {result['note']}")
    return "\n".join(lines)
