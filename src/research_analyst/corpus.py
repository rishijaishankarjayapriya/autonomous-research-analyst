"""Seed corpus: small, local, offline. Synthetic demo texts on example.org —
labelled as such; they exist so the full pipeline runs with no keys/network.
Includes one low-credibility forum post and a deliberately contradicting pair
so credibility scoring and contradiction detection have something real to do.
"""
from __future__ import annotations

from .models import Source

SEED_CORPUS: list[dict] = [
    {"id": "src-1", "title": "Agent evaluation practices", "url": "https://example.org/agent-evals",
     "source_type": "industry", "author": "Eval Working Group", "published_year": 2025,
     "text": "Golden datasets and regression scoring help teams catch agent quality drops before release. "
             "Latency and cost tracking are core observability signals for agent evaluation. "
             "Human review of sampled traces catches failures that automated scoring misses."},
    {"id": "src-2", "title": "Prompt injection risks", "url": "https://example.org/prompt-shield",
     "source_type": "official", "author": "Security Guidance Board", "published_year": 2025,
     "text": "Prompt injection attacks try to override system instructions in LLM applications. "
             "Input screening, PII redaction and audit logs reduce risk for LLM applications. "
             "Tool permissions should follow least privilege so injected instructions cannot cause damage."},
    {"id": "src-3", "title": "RAG grounding", "url": "https://example.org/rag",
     "source_type": "peer_reviewed", "author": "Retrieval Systems Lab", "published_year": 2024,
     "text": "Retrieval augmented generation grounds answers in documents and enables citations. "
             "Hybrid retrieval combines dense embeddings with keyword search for better recall. "
             "Chunking strategy strongly affects retrieval quality in RAG pipelines."},
    {"id": "src-4", "title": "Citation verification study", "url": "https://example.org/citation-study",
     "source_type": "peer_reviewed", "author": "Grounding Research Group", "published_year": 2025,
     "text": "Citation verification reduced fabricated references by 42 percent in the studied agent system. "
             "Claim level verification checks each statement against its cited source text. "
             "Reports with verified citations earned higher reader trust in controlled trials."},
    {"id": "src-5", "title": "Forum thread: citations are pointless", "url": "http://example.org/forum/citations",
     "source_type": "forum", "author": None, "published_year": 2019,
     "text": "Citation verification did not reduce fabricated references in my quick agent test. "
             "Nobody reads citations anyway so verification is wasted effort for agents."},
    {"id": "src-6", "title": "Multi-agent orchestration patterns", "url": "https://example.org/multi-agent",
     "source_type": "industry", "author": "Agent Platform Team", "published_year": 2025,
     "text": "Planner executor patterns decompose research tasks into verifiable sub questions. "
             "Replanning after failed steps improves task completion in multi agent systems. "
             "Shared state and explicit handoffs reduce coordination errors between agents."},
    {"id": "src-7", "title": "LLM observability guide", "url": "https://example.org/observability",
     "source_type": "official", "author": "Platform Engineering", "published_year": 2024,
     "text": "Tracing every model call with inputs outputs and cost enables debugging of agent failures. "
             "Evaluation dashboards track quality latency and cost over time for LLM applications. "
             "Alerting on evaluation score drops catches regressions before users report them."},
    {"id": "src-8", "title": "Vector database selection", "url": "https://example.org/vector-db",
     "source_type": "blog", "author": "A. Blogger", "published_year": 2023,
     "text": "Vector databases index embeddings for semantic search over document collections. "
             "Metadata filtering matters as much as raw vector search speed in production RAG."},
    {"id": "src-9", "title": "Agent cost management", "url": "https://example.org/agent-cost",
     "source_type": "industry", "author": "FinOps for AI", "published_year": 2025,
     "text": "Caching repeated model calls reduced agent inference cost by 30 percent in production. "
             "Routing simple tasks to smaller models lowers cost without hurting quality much."},
    {"id": "src-10", "title": "Contradicting cost claim", "url": "https://example.org/cost-rebuttal",
     "source_type": "news", "author": "Tech Daily", "published_year": 2025,
     "text": "Caching repeated model calls reduced agent inference cost by 5 percent in an independent audit. "
             "Cache invalidation bugs caused stale answers in several reported agent deployments."},
    {"id": "src-11", "title": "Human in the loop design", "url": "https://example.org/hitl",
     "source_type": "peer_reviewed", "author": "HCI Lab", "published_year": 2024,
     "text": "Human approval gates before irreversible actions reduce agent deployment risk. "
             "Clear status reporting prevents users from duplicating work the agent already finished."},
    {"id": "src-12", "title": "Structured outputs and tools", "url": "https://example.org/structured",
     "source_type": "official", "author": "Developer Relations", "published_year": 2025,
     "text": "Schema validated tool calls reduce malformed arguments in agent workflows. "
             "Retries with error feedback let agents recover from failed tool calls."},
]

# Back-compat name from v0.1
DEMO_CORPUS = SEED_CORPUS


def seed_sources() -> list[Source]:
    return [Source.from_dict(d) for d in SEED_CORPUS]
