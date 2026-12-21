"""Planner + replanning. The initial plan decomposes a topic by aspect;
replanning reacts to observed gaps (empty sections, contradictions,
low-credibility evidence) instead of blindly repeating the same queries."""
from __future__ import annotations

from .errors import ValidationError
from .models import PlanStep, ResearchPlan
from .scoring import tokens

ASPECTS = [
    ("overview", "What are the key concepts behind {topic}?"),
    ("risks", "What risks, failures or limitations affect {topic}?"),
    ("practices", "What best practices, patterns or guidance improve {topic}?"),
    ("evidence", "What evidence, evaluation results or studies exist for {topic}?"),
]


def plan(topic: str, aspects: int = 4) -> ResearchPlan:
    if not topic or not topic.strip():
        raise ValidationError("topic must not be empty")
    topic = topic.strip()
    steps = [PlanStep(q.format(topic=topic), aspect=a, rationale=f"{a} aspect of the topic")
             for a, q in ASPECTS[:max(1, aspects)]]
    return ResearchPlan(topic=topic, steps=steps)


def plan_questions(topic: str) -> list[str]:
    """Back-compat helper (v0.1 returned 3 questions; now the aspect list)."""
    return plan(topic).questions


def replan(current: ResearchPlan, *, empty_sections: list[str],
           contradictions: int = 0, low_credibility: bool = False) -> list[PlanStep]:
    """Return NEW steps addressing observed gaps; [] when nothing to fix.

    Empty section -> keyword-refocused query. Contradictions -> a resolution
    step. Only low-credibility evidence -> an authoritative-source step.
    Duplicates of existing questions are never re-added.
    """
    existing = {s.sub_question.lower() for s in current.steps}
    new: list[PlanStep] = []

    def add(step: PlanStep) -> None:
        if step.sub_question.lower() not in existing:
            existing.add(step.sub_question.lower())
            new.append(step)

    if empty_sections:
        # One consolidated refocus step, not one per empty section: repeating
        # near-identical queries against the same corpus adds sections, not evidence.
        focus = sorted({t for q in empty_sections
                        for t in tokens(q) - tokens(current.topic)})
        add(PlanStep(f"What does the evidence say about {current.topic} "
                     f"{' '.join(focus[:4])}?",
                     aspect="evidence", origin="replan",
                     rationale=f"no verified findings for {len(empty_sections)} section(s): "
                               + "; ".join(empty_sections)))
    if contradictions:
        add(PlanStep(f"Which conflicting claims about {current.topic} are best supported?",
                     aspect="resolution", origin="replan",
                     rationale=f"{contradictions} contradiction(s) detected"))
    if low_credibility:
        add(PlanStep(f"What do authoritative sources say about {current.topic}?",
                     aspect="evidence", origin="replan",
                     rationale="collected evidence was low-credibility"))
    if new:
        current.steps.extend(new)
        current.replans += 1
    return new
