"""HTML report: one self-contained file, filterable by KB, severity and rule.

The findings are embedded as compact JSON and the page renders them in the browser,
so a report of thousands of articles stays a single, fast file with no server.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from kbaudit.models import Article, Finding, Rule

TEMPLATES = Path(__file__).parent / "templates"
SNIPPET_LIMIT = 200


def build_data(
    articles: Iterable[Article],
    findings: Iterable[Finding],
    rules: Iterable[Rule],
    manual_checks: Iterable[dict] = (),
    source: str = "",
) -> dict:
    """Shape everything the page needs. Repeated strings (rules, KBs, messages) are stored once
    and referenced by index to keep large reports small."""
    articles = list(articles)
    rules = [r for r in rules if r.enabled]
    rule_idx = {r.id: i for i, r in enumerate(rules)}
    kbs: list[str] = sorted({a.kb_knowledge_base for a in articles})
    kb_idx = {k: i for i, k in enumerate(kbs)}
    messages: list[str] = []
    msg_idx: dict[str, int] = {}

    by_article: dict[str, list] = {a.number: [] for a in articles}
    for f in findings:
        if f.message not in msg_idx:
            msg_idx[f.message] = len(messages)
            messages.append(f.message)
        snippet = f.snippet if len(f.snippet) <= SNIPPET_LIMIT else f.snippet[: SNIPPET_LIMIT - 1] + "…"
        by_article.setdefault(f.article_number, []).append([rule_idx[f.rule_id], msg_idx[f.message], snippet])

    return {
        "meta": {
            "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "source": source,
            "articleCount": len(articles),
        },
        "rules": [{"id": r.id, "description": r.description, "severity": r.severity, "guide": r.guide}
                  for r in rules],
        "kbs": kbs,
        "messages": messages,
        "articles": [
            {"n": a.number, "t": a.title, "kb": kb_idx[a.kb_knowledge_base], "url": a.url,
             "state": a.workflow_state, "f": by_article.get(a.number, [])}
            for a in articles
        ],
        "manual": [{"id": m["id"], "text": m["text"], "guide": m["guide"]} for m in manual_checks],
    }


def script_json(data: dict) -> str:
    """JSON that is safe inside a <script> element (no '</script>' or '<!--' can close it early)."""
    return (json.dumps(data, ensure_ascii=False, separators=(",", ":"))
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def render(data: dict, title: str = "KB style audit") -> str:
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html", "j2"]))
    return env.get_template("report.html.j2").render(title=title, meta=data["meta"], data_json=script_json(data))


def write(
    articles: Iterable[Article],
    findings: Iterable[Finding],
    rules: Iterable[Rule],
    path: str | Path,
    manual_checks: Iterable[dict] = (),
    source: str = "",
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    html = render(build_data(articles, findings, rules, manual_checks, source))
    path.write_text(html, encoding="utf-8")
    return path
