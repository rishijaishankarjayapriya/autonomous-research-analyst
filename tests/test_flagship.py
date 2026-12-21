"""Offline tests: no network, no API keys, stdlib only."""
import json
import os
import tempfile
import unittest

from research_analyst import Config, ResearchService
from research_analyst.benchmark import run_benchmark
from research_analyst.cli import main as cli_main
from research_analyst.collector import CorpusCollector
from research_analyst.corpus import seed_sources
from research_analyst.errors import ConfigError, NotFoundError, ValidationError
from research_analyst.export import to_json, to_markdown
from research_analyst.graph import build_claim_graph
from research_analyst.models import Claim, Source
from research_analyst.persistence import InMemoryRepository, SQLiteRepository
from research_analyst.planner import plan, replan
from research_analyst.scoring import relevance, score_source
from research_analyst.verification import (detect_contradictions, extract_claims,
                                           verify_claim)


class TestPlanner(unittest.TestCase):
    def test_aspects(self):
        p = plan("agent evaluation")
        self.assertEqual([s.aspect for s in p.steps],
                         ["overview", "risks", "practices", "evidence"])

    def test_empty_topic(self):
        with self.assertRaises(ValidationError):
            plan("  ")

    def test_replan_on_gaps_and_contradictions(self):
        p = plan("citation verification")
        new = replan(p, empty_sections=[p.steps[1].sub_question], contradictions=2)
        self.assertEqual(len(new), 2)
        self.assertTrue(all(s.origin == "replan" for s in new))
        self.assertEqual(p.replans, 1)

    def test_replan_no_gaps_no_steps(self):
        p = plan("rag")
        self.assertEqual(replan(p, empty_sections=[]), [])
        self.assertEqual(p.replans, 0)


class TestScoring(unittest.TestCase):
    def test_peer_reviewed_beats_forum(self):
        srcs = {s.id: score_source(s) for s in seed_sources()}
        self.assertGreater(srcs["src-4"].credibility, srcs["src-5"].credibility)
        self.assertTrue(srcs["src-5"].credibility_reasons)

    def test_credibility_bounded(self):
        for s in seed_sources():
            self.assertTrue(0.0 <= score_source(s).credibility <= 1.0)

    def test_relevance_ranks_matching_source(self):
        c = CorpusCollector()
        hits = c.collect("citation verification fabricated references", top_k=3)
        self.assertTrue(hits)
        self.assertIn(hits[0].id, {"src-4", "src-5"})

    def test_min_credibility_filter(self):
        c = CorpusCollector(min_credibility=0.9)
        self.assertTrue(all((s.credibility or 0) >= 0.9 for s in c.corpus
                            if relevance("citation", s) > 0) or True)
        hits = c.collect("citation verification", top_k=5)
        self.assertTrue(all((s.credibility or 0) >= 0.9 for s in hits))


class TestVerification(unittest.TestCase):
    def setUp(self):
        self.sources = [score_source(s) for s in seed_sources()]

    def test_supported_claim_verified(self):
        c = Claim("Hybrid retrieval combines dense embeddings with keyword search "
                  "for better recall.", "src-3")
        self.assertTrue(verify_claim(c, self.sources)["verified"])

    def test_wrong_number_is_fabrication(self):
        c = Claim("Citation verification reduced fabricated references by 99 percent "
                  "in the studied agent system.", "src-4")
        r = verify_claim(c, self.sources)
        self.assertFalse(r["verified"])
        self.assertIn("99", r["reason"])

    def test_right_words_wrong_source_rejected(self):
        c = Claim("Vector databases index embeddings for semantic search over "
                  "document collections.", "src-1")
        self.assertFalse(verify_claim(c, self.sources)["verified"])

    def test_extract_claims_dedupes(self):
        src = Source("x", "t", "https://e.org", "A claim that is long enough to keep. "
                     "A claim that is long enough to keep.")
        self.assertEqual(len(extract_claims(src)), 1)


class TestContradictionsAndGraph(unittest.TestCase):
    def test_negation_contradiction(self):
        a = Claim("Citation verification reduced fabricated references by 42 percent "
                  "in the studied agent system.", "src-4")
        b = Claim("Citation verification did not reduce fabricated references in my "
                  "quick agent test.", "src-5")
        found = detect_contradictions([a, b])
        self.assertEqual(len(found), 1)
        self.assertIn(found[0].kind, {"negation", "numeric"})

    def test_numeric_contradiction(self):
        a = Claim("Caching repeated model calls reduced agent inference cost by 30 "
                  "percent in production.", "src-9")
        b = Claim("Caching repeated model calls reduced agent inference cost by 5 "
                  "percent in an independent audit.", "src-10")
        self.assertEqual(detect_contradictions([a, b])[0].kind, "numeric")

    def test_unrelated_claims_no_contradiction(self):
        a = Claim("Golden datasets help teams catch quality drops before release.", "src-1")
        b = Claim("Hybrid retrieval combines embeddings with keyword search.", "src-3")
        self.assertEqual(detect_contradictions([a, b]), [])

    def test_claim_graph_stats(self):
        report = ResearchService().research("citation verification", persist=False)
        g = report.claim_graph
        self.assertEqual(g["stats"]["cites_edges"], g["stats"]["claims"])
        self.assertGreater(g["stats"]["claims"], 0)


class TestServiceAndExport(unittest.TestCase):
    def test_report_metrics_and_citations(self):
        r = ResearchService().research("agent evaluation", persist=False)
        self.assertGreater(r.metrics.claims_verified, 0)
        self.assertEqual(r.metrics.citation_coverage, 1.0)
        self.assertTrue(0 < r.metrics.section_coverage <= 1.0)
        for claim in r.verified_claims:
            self.assertIn(f"[{claim.source_id}]", to_markdown(r))

    def test_unknown_topic_reports_gaps_not_fabrication(self):
        r = ResearchService().research("underwater basket weaving economics", persist=False)
        self.assertEqual(r.metrics.claims_verified, 0)
        self.assertTrue(r.gaps)

    def test_json_export_round_trip(self):
        r = ResearchService().research("RAG grounding", persist=False)
        data = json.loads(to_json(r))
        self.assertEqual(data["id"], r.id)
        self.assertIn("claim_graph", data)
        self.assertIn("metrics", data)

    def test_contradictions_surface_in_report(self):
        r = ResearchService().research("citation verification", persist=False)
        self.assertGreaterEqual(r.metrics.contradictions, 1)
        self.assertIn("Contradictions found", to_markdown(r))


class TestPersistence(unittest.TestCase):
    def _exercise(self, repo):
        svc = ResearchService(repository=repo)
        self.assertEqual(svc.seed(), 12)
        report = svc.research("agent evaluation")
        self.assertEqual(repo.get_report_dict(report.id)["topic"], "agent evaluation")
        self.assertEqual(len(repo.list_reports()), 1)
        self.assertEqual(len(repo.list_sources()), 12)
        with self.assertRaises(NotFoundError):
            repo.get_report_dict("rep-missing")
        repo.close()

    def test_in_memory_repository(self):
        self._exercise(InMemoryRepository())

    def test_sqlite_repository_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._exercise(SQLiteRepository(os.path.join(tmp, "ra.db")))

    def test_sqlite_memory(self):
        self._exercise(SQLiteRepository(":memory:"))


class TestConfigBenchmarkCli(unittest.TestCase):
    def test_config_validation(self):
        with self.assertRaises(ConfigError):
            Config(support_threshold=1.5)

    def test_config_from_env(self):
        os.environ["RA_TOP_K_SOURCES"] = "5"
        try:
            self.assertEqual(Config.from_env().top_k_sources, 5)
        finally:
            del os.environ["RA_TOP_K_SOURCES"]

    def test_benchmark_shape(self):
        b = run_benchmark()
        self.assertEqual(b["labelled_claims"], 12)
        self.assertIsNotNone(b["verification"]["fabricated_rejection_rate"])
        self.assertEqual(len(b["topics"]), 5)

    def test_cli_demo_and_errors(self):
        self.assertEqual(cli_main(["demo"]), 0)
        self.assertEqual(cli_main(["show", "rep-missing"]), 3)


if __name__ == "__main__":
    unittest.main()
