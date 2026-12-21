"""CLI: python -m research_analyst {demo,research,benchmark,seed,list,show,export,sources}

Exit codes: 0 ok, 2 validation/config error, 3 not found.
"""
from __future__ import annotations

import argparse
import json
import sys

from .benchmark import format_benchmark, run_benchmark
from .config import Config, configure_logging
from .errors import NotFoundError, ResearchError
from .export import to_json, to_markdown
from .persistence import SQLiteRepository, make_repository
from .services import ResearchService


def _service(args) -> ResearchService:
    config = Config(db_path=args.db) if args.db else Config.from_env()
    repo = SQLiteRepository(args.db) if args.db else make_repository(config.db_path)
    return ResearchService(repository=repo, config=config)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="research-analyst",
                                     description="Verified-citation research analyst (offline demo corpus)")
    parser.add_argument("--db", help="SQLite file for persistence (default: in-memory / RA_DB_PATH)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run the demo topic and print the cited report")
    p = sub.add_parser("research", help="research a topic")
    p.add_argument("topic")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("--out", help="write report to this file instead of stdout")
    sub.add_parser("benchmark", help="run the honest offline benchmark")
    sub.add_parser("seed", help="seed the corpus into the repository")
    sub.add_parser("list", help="list persisted reports")
    sub.add_parser("sources", help="list persisted sources with credibility")
    p = sub.add_parser("show", help="show a persisted report as JSON")
    p.add_argument("report_id")
    p = sub.add_parser("export", help="export a persisted report")
    p.add_argument("report_id")
    p.add_argument("--format", choices=["markdown", "json"], default="json")
    p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    configure_logging("WARNING")

    try:
        if args.cmd == "benchmark":
            print(format_benchmark(run_benchmark()))
            return 0
        service = _service(args)
        if args.cmd == "demo":
            print(to_markdown(service.research("agent evaluation and citation verification")))
        elif args.cmd == "research":
            report = service.research(args.topic)
            text = to_markdown(report) if args.format == "markdown" else to_json(report)
            if args.out:
                with open(args.out, "w", encoding="utf-8") as fh:
                    fh.write(text)
                print(f"wrote {args.out} (report {report.id})")
            else:
                print(text)
        elif args.cmd == "seed":
            print(f"seeded {service.seed()} sources")
        elif args.cmd == "list":
            for r in service.repository.list_reports():
                print(f"{r['id']}  {r['created_at']}  verified={r['verified_claims']}  {r['topic']}")
        elif args.cmd == "sources":
            for s in service.repository.list_sources():
                print(f"[{s.id}] credibility={s.credibility} type={s.source_type}  {s.title}")
        elif args.cmd == "show":
            print(json.dumps(service.repository.get_report_dict(args.report_id), indent=2))
        elif args.cmd == "export":
            data = service.repository.get_report_dict(args.report_id)
            if args.format == "json":
                text = json.dumps(data, indent=2)
            else:
                # Re-render Markdown from the stored dict's essentials.
                lines = [f"# Research brief: {data['topic']}", ""]
                for sec in data["sections"]:
                    lines.append(f"## {sec['sub_question']}")
                    lines += [f"- {f}" for f in sec["findings"]] or ["- _No verified findings._"]
                    lines.append("")
                lines.append("## Sources")
                lines += [f"- [{s['id']}] {s['title']} — {s['url']}" for s in data["sources"]]
                text = "\n".join(lines) + "\n"
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"wrote {args.out}")
        return 0
    except NotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    except ResearchError as exc:
        print(f"error [{exc.code}]: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
