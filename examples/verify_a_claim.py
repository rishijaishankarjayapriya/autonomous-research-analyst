"""The hard gate: a fabricated number is rejected even with perfect wording."""
from research_analyst.corpus import seed_sources
from research_analyst.models import Claim
from research_analyst.verification import verify_claim

sources = seed_sources()
for text in [
    "Citation verification reduced fabricated references by 42 percent in the studied agent system.",
    "Citation verification reduced fabricated references by 99 percent in the studied agent system.",
]:
    print(verify_claim(Claim(text, "src-4"), sources))
