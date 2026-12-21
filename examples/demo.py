"""Demo: full pipeline on the offline seed corpus. No keys, no network."""
from research_analyst import ResearchService
from research_analyst.export import to_markdown

if __name__ == "__main__":
    report = ResearchService().research("agent evaluation and citation verification")
    print(to_markdown(report))
