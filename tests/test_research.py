import unittest
from research_analyst.core import Claim, ResearchAnalyst, plan, verify_claim, DEMO_CORPUS
class TestResearch(unittest.TestCase):
    def test_plan_has_steps(self): self.assertGreaterEqual(len(plan("agent evaluation")),3)
    def test_report_with_citations(self):
        r=ResearchAnalyst().research("agent evaluation and observability")
        self.assertGreater(r["verified_claims"],0)
        self.assertIn("[src-",r["report_markdown"]); self.assertIn("## Sources",r["report_markdown"])
    def test_fabricated_claim_rejected(self):
        fake=Claim("The moon is made of cheese and agents love it.","src-1",1.0)
        self.assertFalse(verify_claim(fake,DEMO_CORPUS)["verified"])
    def test_missing_source_rejected(self):
        self.assertFalse(verify_claim(Claim("Anything at all here.","nope",1.0),DEMO_CORPUS)["verified"])
    def test_empty_topic(self):
        with self.assertRaises(ValueError): ResearchAnalyst().research(" ")
if __name__=="__main__": unittest.main()
