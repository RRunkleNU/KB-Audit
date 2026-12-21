"""Rules engine: loads rules from YAML and runs them against articles.

Rules live in rules/style_rules.yaml. Each rule's `type` picks a check function
from kbaudit.checks.CHECKS; adding a new rule type means adding one function there.
"""

from __future__ import annotations

import re
import warnings
from collections.abc import Iterable
from pathlib import Path

import yaml

from kbaudit.checks import CHECKS
from kbaudit.models import Article, Finding, Rule

DEFAULT_RULES = Path(__file__).resolve().parents[2] / "rules" / "style_rules.yaml"
RULE_FIELDS = {"id", "description", "severity", "type", "params", "enabled", "guide"}

__all__ = ["CHECKS", "DEFAULT_RULES", "audit", "load_manual_checks", "load_rules"]


def load_rules(path: str | Path = DEFAULT_RULES) -> list[Rule]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    rules = []
    for entry in data.get("rules", []):
        extra = set(entry) - RULE_FIELDS
        if extra:
            raise ValueError(f"Rule {entry.get('id')}: unknown field(s) {sorted(extra)}")
        rules.append(Rule(**entry))
    ids = [r.id for r in rules]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"Duplicate rule ids in {path}: {sorted(dupes)}")
    for r in rules:  # catch mistakes when the file loads, not mid-audit
        if "pattern" in r.params:
            re.compile(r.params["pattern"])
        for t in r.params.get("terms", []):
            re.compile(t["wrong"])
        for key, value in r.params.items():
            if isinstance(value, list) and any(isinstance(v, bool) for v in value):
                raise ValueError(f"Rule {r.id}: '{key}' has a true/false value. YAML reads unquoted "
                                 "on/off/yes/no as true/false, so put those words in quotes.")
    return rules


def load_manual_checks(path: str | Path = DEFAULT_RULES) -> list[dict]:
    """The editor checklist: guidelines a script can't judge (shown in the report, never findings)."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    items = data.get("manual_checks", [])
    for item in items:
        missing = {"id", "text", "guide"} - set(item)
        if missing:
            raise ValueError(f"Manual check {item.get('id')}: missing {sorted(missing)}")
    return items


def audit(articles: Iterable[Article], rules: Iterable[Rule]) -> list[Finding]:
    rules = [r for r in rules if r.enabled]
    for r in rules:
        if r.type not in CHECKS:
            warnings.warn(f"Rule {r.id}: type {r.type!r} is not implemented yet; skipped.", stacklevel=2)
    active = [r for r in rules if r.type in CHECKS]

    findings: list[Finding] = []
    for article in articles:
        for rule in active:
            findings.extend(CHECKS[rule.type](article, rule))
    return findings
