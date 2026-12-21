"""Command line: kbaudit --source local --kb "IT Services" --csv findings.csv"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from kbaudit import engine
from kbaudit.reporters import csv_reporter
from kbaudit.sources import local_source


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="kbaudit", description="Audit KB articles against the style guide.")
    p.add_argument("--source", choices=["api", "portal", "local"], default="local")
    p.add_argument("--kb", help="KB name or sys_id. Omit to audit every KB.")
    p.add_argument("--path", default="samples", help="Folder of HTML files for --source local (default: samples).")
    p.add_argument("--rules", default=str(engine.DEFAULT_RULES), help="Rules YAML file.")
    p.add_argument("--csv", help="Write findings to this CSV file.")
    p.add_argument("--out", help="Write an HTML report here (not built yet).")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # Windows consoles can't print every character

    if args.source != "local":
        print(f"--source {args.source} isn't built yet. Use --source local for now.", file=sys.stderr)
        return 2
    if args.out:
        print("The HTML report (--out) isn't built yet; use --csv.", file=sys.stderr)
        return 2

    articles = local_source.load(args.path, kb=args.kb)
    rules = engine.load_rules(args.rules)
    findings = engine.audit(articles, rules)

    flagged = len({f.article_number for f in findings})
    by_sev = Counter(f.severity for f in findings)
    print(f"Audited {len(articles)} article(s) with {len(rules)} rule(s).")
    print(f"{len(findings)} finding(s) in {flagged} article(s): "
          + ", ".join(f"{by_sev[s]} {s}" for s in ("error", "warning", "info")))

    if args.csv:
        out = csv_reporter.write(findings, args.csv)
        print(f"CSV written to {Path(out).resolve()}")
    else:
        for f in findings:
            print(f"  {f.article_number}  [{f.severity}] {f.rule_id}: {f.message}\n      {f.snippet}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
