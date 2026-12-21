"""Claim extraction, citation verification, contradiction detection.

Verification is a hard gate: token support against the *cited* source, plus an
exact-number check (a claim citing "42%" to a source saying "5%" is fabricated
even if every word matches). Unsupported claims are rejected, never published.
This is lexical grounding, not semantic entailment — see docs/ARCHITECTURE.md.
"""
from __future__ import annotations

import re

from .models import Claim, Contradiction, Source
from .scoring import numbers, tokens

NEGATIONS = {"not", "no", "never", "cannot", "fails", "failed", "without", "lacks", "none"}
ANTONYMS = [("increase", "decrease"), ("increases", "decreases"), ("improves", "worsens"),
            ("higher", "lower"), ("reduces", "raises"), ("faster", "slower"),
            ("effective", "ineffective"), ("safe", "unsafe")]


def extract_claims(source: Source | dict, min_chars: int = 25) -> list[Claim]:
    if isinstance(source, dict):
        source = Source.from_dict(source)
    claims, seen = [], set()
    for sent in re.split(r"(?<=[.!?])\s+", source.text):
        sent = sent.strip()
        key = sent.lower()
        if len(sent) > min_chars and key not in seen:
            seen.add(key)
            claims.append(Claim(sent, source.id))
    return claims


def support_score(claim_text: str, source_text: str) -> tuple[float, str]:
    ct, st = tokens(claim_text), tokens(source_text)
    if not ct:
        return 0.0, "claim has no content tokens"
    support = len(ct & st) / len(ct)
    missing_numbers = [n for n in numbers(claim_text) if n not in numbers(source_text)]
    if missing_numbers:
        # A wrong number is a fabrication even inside otherwise-supported text.
        return round(min(support, 0.3), 3), f"number(s) {missing_numbers} not in cited source"
    return round(support, 3), "token support against cited source"


def verify_claim(claim: Claim, sources: list[Source | dict],
                 threshold: float = 0.6) -> dict:
    """Verify one claim against its cited source. Returns a result dict and
    stamps claim.support / claim.verified / claim.reason."""
    normalised = [s if isinstance(s, Source) else Source.from_dict(s) for s in sources]
    src = next((s for s in normalised if s.id == claim.source_id), None)
    if src is None:
        claim.support, claim.verified, claim.reason = 0.0, False, "source missing"
        return {"claim": claim.text, "source_id": claim.source_id, "verified": False,
                "support": 0.0, "reason": "source missing"}
    support, reason = support_score(claim.text, src.text)
    claim.support, claim.verified, claim.reason = support, support >= threshold, reason
    return {"claim": claim.text, "source_id": claim.source_id,
            "verified": claim.verified, "support": support, "reason": reason}


def _negated(text: str) -> bool:
    words = set(re.findall(r"[a-z']+", text.lower()))
    return bool(words & NEGATIONS) or any(w.endswith("n't") for w in words)


def detect_contradictions(claims: list[Claim], min_overlap: float = 0.45) -> list[Contradiction]:
    """Pairwise check over verified claims from *different* sources.

    Kinds: negation (one side negates a shared proposition), numeric (same
    claim, different numbers), direction (antonym verbs). High token overlap
    is required first, so unrelated claims never pair up.
    """
    out: list[Contradiction] = []
    uniq = {c.id: c for c in claims}
    items = list(uniq.values())
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if a.source_id == b.source_id:
                continue
            ta, tb = tokens(a.text), tokens(b.text)
            if not ta or not tb:
                continue
            overlap = len(ta & tb) / min(len(ta), len(tb))
            if overlap < min_overlap:
                continue
            na, nb = numbers(a.text), numbers(b.text)
            if na and nb and set(na) != set(nb):
                out.append(Contradiction(a.text, b.text, a.source_id, b.source_id, "numeric",
                                         f"numbers differ: {na} vs {nb} (overlap {overlap:.2f})"))
            elif _negated(a.text) != _negated(b.text):
                out.append(Contradiction(a.text, b.text, a.source_id, b.source_id, "negation",
                                         f"one side negates the shared claim (overlap {overlap:.2f})"))
            else:
                wa, wb = set(a.text.lower().split()), set(b.text.lower().split())
                for x, y in ANTONYMS:
                    if (x in wa and y in wb) or (y in wa and x in wb):
                        out.append(Contradiction(a.text, b.text, a.source_id, b.source_id,
                                                 "direction", f"opposite direction: {x} vs {y}"))
                        break
    return out
