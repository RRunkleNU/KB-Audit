"""Checks that read the article's visible text (title or body)."""

from __future__ import annotations

import re
from collections.abc import Iterator

from kbaudit.checks.common import flags, mask, snippet
from kbaudit.models import Article, Finding, Rule


def field_text(article: Article, field: str) -> str:
    if field == "title":
        return article.title
    if field == "body":
        return article.plain_text
    raise ValueError(f"Unknown field {field!r} (use 'title' or 'body')")


def fields(params: dict, default: str = "body") -> tuple[str, ...]:
    f = params.get("field", default)
    return ("title", "body") if f == "both" else (f,)


def check_regex(article: Article, rule: Rule) -> Iterator[Finding]:
    """Text must not match `pattern` (mode: forbid), or must match it (mode: require).

    params: pattern, field (body|title|both, default body), mode (forbid|require),
            case_sensitive (default false), multiline (default false),
            exceptions (phrases to ignore), message (optional, shown instead of description).
    """
    p = rule.params
    regex = re.compile(p["pattern"], flags(p))
    msg = p.get("message", "")
    for field in fields(p):
        text = field_text(article, field)
        searchable = mask(text, p.get("exceptions", []))
        if p.get("mode", "forbid") == "require":
            if not regex.search(searchable):
                yield Finding.for_article(article, rule, snippet=text[:120], message=msg)
            continue
        for m in regex.finditer(searchable):
            yield Finding.for_article(article, rule, snippet=snippet(text, m.start(), m.end()), message=msg)


def check_preferred_terms(article: Article, rule: Rule) -> Iterator[Finding]:
    """Flag wrong terms and say what to use instead.

    params: terms: list of {wrong: <regex>, right: <text>, case_sensitive?, note?},
            field (title|body|both, default both), case_sensitive (default false),
            exceptions (phrases to ignore).
    """
    p = rule.params
    for field in fields(p, default="both"):
        text = field_text(article, field)
        searchable = mask(text, p.get("exceptions", []))
        for term in p["terms"]:
            regex = re.compile(term["wrong"], flags(p, term.get("case_sensitive")))
            for m in regex.finditer(searchable):
                found = text[m.start():m.end()]
                message = f"Use '{term['right']}' instead of '{found}'."
                if term.get("note"):
                    message += " " + term["note"]
                yield Finding.for_article(article, rule, snippet=snippet(text, m.start(), m.end()), message=message)


def check_first_reference(article: Article, rule: Rule) -> Iterator[Finding]:
    """A short form may only appear after the full name has been used.

    params: pairs: list of {full: <exact text>, short: <regex>}.
    """
    text = article.plain_text
    for pair in rule.params["pairs"]:
        short_m = re.search(pair["short"], text)
        if not short_m:
            continue
        full_at = text.find(pair["full"])
        if full_at == -1 or full_at > short_m.start():
            yield Finding.for_article(
                article, rule,
                snippet=snippet(text, short_m.start(), short_m.end()),
                message=f"Write '{pair['full']}' in full before using '{short_m.group()}'.",
            )


ACRONYM_TOKEN = re.compile(r"\b([A-Z]{2,6})(?:s|'s)?\b")


def check_acronyms(article: Article, rule: Rule) -> Iterator[Finding]:
    """Spell out each acronym on first use, with the acronym in parentheses.

    params: allowed (acronyms everyone knows), ignore_phrases (proper nouns to skip),
            shouted_words (all-caps words used for emphasis, not acronyms).
    """
    p = rule.params
    allowed = {a.upper() for a in p.get("allowed", [])} | {w.upper() for w in p.get("shouted_words", [])}
    raw = article.plain_text
    text = mask(raw, p.get("ignore_phrases", []))

    seen: set[str] = set()
    for m in ACRONYM_TOKEN.finditer(text):
        acro = m.group(1)
        if acro in seen or acro in allowed:
            continue
        seen.add(acro)
        # The same word in normal case elsewhere means it's emphasis or a UI label, not an acronym.
        if any(w.group() != acro for w in re.finditer(rf"\b{acro}\b", raw, re.IGNORECASE)):
            continue
        # "Full Name (ACRO)" or "ACRO (Full Name)"; position = where the acronym itself sits
        spots = [e.start() + 1 for e in [re.search(rf"\({acro}s?\)", raw)] if e]
        spots += [e.start() for e in [re.search(rf"\b{acro}s?\s*\([A-Za-z][^)]{{3,}}\)", raw)] if e]
        if not spots:
            yield Finding.for_article(
                article, rule, snippet=snippet(raw, m.start(), m.end()),
                message=f"Spell out '{acro}' the first time it appears, then put '{acro}' in parentheses.",
            )
        else:
            if min(spots) > m.start():
                yield Finding.for_article(
                    article, rule, snippet=snippet(raw, m.start(), m.end()),
                    message=f"'{acro}' is used before it's spelled out. Move the full name to the first use.",
                )
