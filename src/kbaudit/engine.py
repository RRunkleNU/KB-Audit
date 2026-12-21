"""Rules engine: loads rules from YAML and runs them against articles.

Rules live in rules/style_rules.yaml. Each rule's `type` picks a check function
from CHECKS below; adding a new rule type means adding one function here.
"""

from __future__ import annotations

import re
import warnings
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

import yaml

from kbaudit.models import Article, Finding, Rule

DEFAULT_RULES = Path(__file__).resolve().parents[2] / "rules" / "style_rules.yaml"
SNIPPET_RADIUS = 40


# ---------------------------------------------------------------- loading

def load_rules(path: str | Path = DEFAULT_RULES) -> list[Rule]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    rules = [Rule(**entry) for entry in data.get("rules", [])]
    ids = [r.id for r in rules]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"Duplicate rule ids in {path}: {sorted(dupes)}")
    return rules


# ---------------------------------------------------------------- helpers

def snippet(text: str, start: int, end: int, radius: int = SNIPPET_RADIUS) -> str:
    """The match with some context on each side, on one line."""
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    out = text[left:right].replace("\n", " ")
    return ("…" if left > 0 else "") + out + ("…" if right < len(text) else "")


def _field_text(article: Article, field: str) -> str:
    if field == "title":
        return article.title
    if field == "body":
        return article.plain_text
    raise ValueError(f"Unknown field {field!r} (use 'title' or 'body')")


def _mask(text: str, exceptions: Iterable[str]) -> str:
    """Blank out allowed phrases (same length, so match positions stay valid)."""
    for phrase in exceptions:
        text = re.sub(re.escape(phrase), lambda m: " " * len(m.group()), text, flags=re.IGNORECASE)
    return text


def _flags(params: dict) -> int:
    return 0 if params.get("case_sensitive", False) else re.IGNORECASE


# ---------------------------------------------------------------- checks

def check_regex(article: Article, rule: Rule) -> Iterator[Finding]:
    """Text must not match `pattern` (mode: forbid), or must match it (mode: require).

    params: pattern, field (body|title, default body), mode (forbid|require),
            case_sensitive (default false), exceptions (phrases to ignore).
    """
    p = rule.params
    field = p.get("field", "body")
    text = _field_text(article, field)
    searchable = _mask(text, p.get("exceptions", []))
    regex = re.compile(p["pattern"], _flags(p))

    if p.get("mode", "forbid") == "require":
        if not regex.search(searchable):
            yield Finding.for_article(article, rule, snippet=text[:120])
        return

    for m in regex.finditer(searchable):
        yield Finding.for_article(article, rule, snippet=snippet(text, m.start(), m.end()))


def check_preferred_terms(article: Article, rule: Rule) -> Iterator[Finding]:
    """Flag wrong terms and say what to use instead.

    params: terms: list of {wrong: <regex>, right: <text>}, field (default body),
            case_sensitive (default false).
    """
    p = rule.params
    for field in ("title", "body") if p.get("field", "both") == "both" else (p["field"],):
        text = _field_text(article, field)
        for term in p["terms"]:
            regex = re.compile(term["wrong"], term.get("flags", _flags(p)))
            for m in regex.finditer(text):
                yield Finding.for_article(
                    article,
                    rule,
                    snippet=snippet(text, m.start(), m.end()),
                    message=f"Use '{term['right']}' instead of '{m.group()}'.",
                )


def check_html_link_text(article: Article, rule: Rule) -> Iterator[Finding]:
    """Links must describe where they go: no 'click here', no bare URLs.

    params: banned (list of link texts, compared case-insensitively),
            flag_bare_urls (default true).
    """
    p = rule.params
    banned = {t.strip().lower() for t in p.get("banned", [])}
    for a in article.soup.find_all("a", href=True):
        label = a.get_text(" ", strip=True)
        low = label.lower().rstrip(".")
        if low in banned:
            yield Finding.for_article(article, rule, snippet=f'<a> "{label}" → {a["href"]}')
        elif p.get("flag_bare_urls", True) and re.match(r"^(https?://|www\.)", low):
            yield Finding.for_article(
                article, rule, snippet=f'<a> "{label}"',
                message="Link text is a bare URL. Use a descriptive phrase instead.",
            )


def check_html_img_alt(article: Article, rule: Rule) -> Iterator[Finding]:
    """Every image needs alt text that isn't empty or a file name."""
    for img in article.soup.find_all("img"):
        alt = (img.get("alt") or "").strip()
        src = img.get("src", "")
        if not alt or re.fullmatch(r"[\w\-. ]+\.(png|jpe?g|gif|svg|webp)", alt, re.IGNORECASE):
            yield Finding.for_article(article, rule, snippet=f'<img src="{src[-60:]}" alt="{alt}">')


CHECKS: dict[str, Callable[[Article, Rule], Iterable[Finding]]] = {
    "regex": check_regex,
    "preferred_terms": check_preferred_terms,
    "html_link_text": check_html_link_text,
    "html_img_alt": check_html_img_alt,
}


# ---------------------------------------------------------------- running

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
