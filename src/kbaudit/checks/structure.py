"""Checks on article structure: headings, intro, horizontal lines, table of contents,
'Back to top' links, keywords and the Notes field."""

from __future__ import annotations

import re
from collections.abc import Iterator

from bs4 import Tag

from kbaudit.checks.common import mask, short
from kbaudit.models import Article, Finding, Rule

TOC_TITLE = re.compile(r"^\s*(table of contents|contents|in this article)\s*:?\s*$", re.I)


def _headings(article: Article) -> list[tuple[int, str, Tag]]:
    return [(int(h.name[1]), h.get_text(" ", strip=True), h)
            for h in article.soup.find_all(re.compile(r"^h[1-6]$"))]


# ---------------------------------------------------------------- headings

def check_headings(article: Article, rule: Rule) -> Iterator[Finding]:
    """Heading 2 for sections, Heading 3 for sub-sections; sentence case; imperative, no '-ing'.

    params: allowed_levels (default [2, 3]), proper_nouns, stopwords, gerund_exceptions,
            checks (subset of levels, order, gerund, sentence_case).
    """
    p = rule.params
    checks = set(p.get("checks", ["levels", "order", "gerund", "sentence_case"]))
    allowed = set(p.get("allowed_levels", [2, 3]))
    stop = {w.lower() for w in p.get("stopwords", [])}
    not_gerunds = {w.lower() for w in p.get("gerund_exceptions", [])}
    proper = p.get("proper_nouns", [])

    seen_h2 = False
    for level, text, _ in _headings(article):
        if not text:
            continue
        label = f"h{level}: {short(text, 80)}"
        if "levels" in checks and level not in allowed:
            yield Finding.for_article(article, rule, snippet=label,
                                      message="Use Heading 2 for sections and Heading 3 for sub-sections only.")
        if "order" in checks and level == 3 and not seen_h2:
            yield Finding.for_article(article, rule, snippet=label,
                                      message="This sub-section (Heading 3) comes before any section (Heading 2).")
        seen_h2 = seen_h2 or level == 2
        if TOC_TITLE.match(text) or text.rstrip().endswith("?"):
            continue  # TOC title, or a question heading in the reader's words
        first = re.split(r"\s+", text)[0].strip(".,:;'\"")
        if "gerund" in checks and first.lower().endswith("ing") and len(first) > 4 \
                and first.lower() not in not_gerunds:
            yield Finding.for_article(article, rule, snippet=label,
                                      message=f"Start the heading with an action verb, not '{first}' "
                                              f"(for example, 'Install', not 'Installing').")
        if "sentence_case" in checks:
            probe = re.sub(r"'[^']{2,60}'|\"[^\"]{2,60}\"|‘[^’]{2,60}’", " ", text)  # quoted UI text
            probe = mask(probe, proper)
            words = [w.strip(".,:;?!()'\"") for w in probe.split()]
            content = [w for w in words[1:] if w.isalpha() and len(w) > 2 and w.lower() not in stop]
            capped = [w for w in content if w[0].isupper()]
            if len(content) >= 2 and len(capped) / len(content) >= 0.6:
                yield Finding.for_article(article, rule, snippet=label,
                                          message="Use sentence case in headings: capitalize only the first word "
                                                  f"and proper nouns ({', '.join(capped[:4])}).")


# ---------------------------------------------------------------- intro + horizontal lines

# Editor wrappers and empty spacer paragraphs that can sit between an <hr> and the next
# <h2>. Possessive quantifiers and non-overlapping alternatives keep this fast.
SPACER = re.compile(r"(?:<div[^>]*>|</div>|<p[^>]*>(?:&nbsp;|\s|<br\s*/?>)*+</p>|<br\s*/?>|\s)++\Z", re.I)
LOOKBACK = 3000  # only the markup just before a heading matters


def check_structure(article: Article, rule: Rule) -> Iterator[Finding]:
    """Intro first, then a horizontal line; a horizontal line before every Heading 2.

    params: checks (subset of intro, hr_after_intro, hr_before_h2).
    """
    checks = set(rule.params.get("checks", ["intro", "hr_after_intro", "hr_before_h2"]))
    soup = article.soup

    first = None
    for el in soup.find_all(True):
        if el.name in ("div", "span", "section", "article", "body", "html"):
            continue
        if el.name in ("hr", "br") or el.get_text(strip=True) or el.name in ("img", "table"):
            first = el
            break
    if "intro" in checks and first is not None and (
            first.name not in ("p", "strong", "em", "b", "i", "a") or first.find_parent(["li", "td"])):
        yield Finding.for_article(article, rule, snippet=f"starts with <{first.name}>: {short(first.get_text(' ', strip=True), 60)}",
                                  message="Start the article with an intro paragraph that briefly describes the topic.")

    blocks = [el for el in soup.find_all(["p", "ul", "ol", "table", "h2", "h3", "img"]) if el.find_parent(["li", "td", "th"]) is None]
    if "hr_after_intro" in checks and soup.find("hr") is None and len(blocks) > 2:
        yield Finding.for_article(article, rule, snippet=short(article.plain_text, 60),
                                  message="Add a horizontal line after the intro, before the solution or explanation.")

    if "hr_before_h2" in checks:
        html = str(soup)
        for m in re.finditer(r"<h2[^>]*>(.*?)</h2>", html, re.S | re.I):
            if not html[:m.start()].strip():
                continue  # nothing before it; the intro check covers this
            before = SPACER.sub("", html[max(0, m.start() - LOOKBACK):m.start()])
            if not re.search(r"<hr\s*/?>$", before, re.I):
                title = re.sub(r"<[^>]+>", "", m.group(1)).strip()
                yield Finding.for_article(article, rule, snippet=f"h2: {short(title, 80)}",
                                          message="Put a horizontal line before each new section (Heading 2).")


# ---------------------------------------------------------------- long articles

BACK_TO_TOP = re.compile(r"^\s*back to top\.?\s*$", re.I)


def _sections(article: Article) -> list[tuple[str, list[Tag]]]:
    """(heading text, elements up to the next h2) for each h2 that isn't the TOC title."""
    out = []
    for h2 in article.soup.find_all("h2"):
        title = h2.get_text(" ", strip=True)
        if TOC_TITLE.match(title):
            continue
        els = []
        for sib in h2.find_all_next():
            if sib.name == "h2":
                break
            els.append(sib)
        out.append((title, els))
    return out


def _has_toc(article: Article) -> bool:
    soup = article.soup
    if any(TOC_TITLE.match(t.get_text(" ", strip=True)) for t in soup.find_all(["h2", "h3", "p", "strong", "div"])
           if len(t.get_text(strip=True)) < 40):
        return True
    first_h2 = next((h for h in soup.find_all("h2") if not TOC_TITLE.match(h.get_text(strip=True))), None)
    for lst in soup.find_all(["ul", "ol"]):
        if first_h2 is not None and lst in first_h2.find_all_previous():
            links = lst.find_all("a", href=True)
            if len(links) >= 2 and all(a["href"].startswith("#") for a in links):
                return True
    return False


def check_long_article(article: Article, rule: Rule) -> Iterator[Finding]:
    """Articles with several sections need a table of contents and a 'Back to top'
    link at the end of each section.

    params: min_sections (default 3), checks (subset of toc, back_to_top).
    """
    p = rule.params
    checks = set(p.get("checks", ["toc", "back_to_top"]))
    sections = _sections(article)
    if len(sections) < p.get("min_sections", 3):
        return
    if "toc" in checks and not _has_toc(article):
        yield Finding.for_article(article, rule, snippet=f"{len(sections)} sections",
                                  message="This article has several sections. Add a table of contents after the intro.")
    if "back_to_top" in checks:
        for title, els in sections:
            if not any(e.name == "a" and BACK_TO_TOP.match(e.get_text(" ", strip=True)) for e in els):
                yield Finding.for_article(article, rule, snippet=f"h2: {short(title, 80)}",
                                          message="End this section with a 'Back to top' link.")


# ---------------------------------------------------------------- metadata fields

def check_keywords(article: Article, rule: Rule) -> Iterator[Finding]:
    """Keywords: comma-separated single words; multi-word phrases joined with underscores."""
    if article.keywords is None:
        return  # the source didn't provide keywords
    kw = article.keywords.strip()
    if not kw:
        yield Finding.for_article(article, rule, snippet="(empty)",
                                  message="Add keywords: comma-separated words a reader would search for.")
        return
    if "," not in kw and re.search(r"\s", kw):
        yield Finding.for_article(article, rule, snippet=short(kw, 100),
                                  message="Separate keywords with commas, and join multi-word phrases "
                                          "with underscores (swipe_to_print).")
        return
    for entry in (e.strip() for e in kw.split(",")):
        if re.search(r"\s", entry):
            fixed = re.sub(r"\s+", "_", entry)
            yield Finding.for_article(article, rule, snippet=entry,
                                      message=f"Join multi-word keywords with underscores: '{fixed}'.")


def check_notes_urls(article: Article, rule: Rule) -> Iterator[Finding]:
    """Every link used in the article is listed in the Notes field."""
    if article.notes is None:
        return  # the source didn't provide the Notes field
    notes = article.notes.lower()
    seen = set()
    for a in article.soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")) or href in seen:
            continue
        seen.add(href)
        if href.lower().rstrip("/") not in notes:
            yield Finding.for_article(article, rule, snippet=short(href, 100),
                                      message="List this link in the Notes field so broken links are easy to find.")
