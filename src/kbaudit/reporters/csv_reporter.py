"""CSV export of findings, one row per finding."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from kbaudit.models import Finding

COLUMNS = ["article_number", "title", "kb", "rule_id", "severity", "message", "snippet", "link"]


def write(findings: Iterable[Finding], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig so Excel opens accented characters and curly quotes correctly
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for finding in findings:
            writer.writerow({c: getattr(finding, c) for c in COLUMNS})
    return path
