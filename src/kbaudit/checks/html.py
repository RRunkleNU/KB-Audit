"""Checks that read the article's HTML markup: links, images, tables, lists, notes."""

from __future__ import annotations

import re
from collections.abc import Iterator
from urllib.parse import unquote, urlparse

from bs4 import NavigableString, Tag

from kbaudit.checks.common import first_text_node, has_ancestor, own_text, px, short, style_value
from kbaudit.models import Article, Finding, Rule

FILE_NAME = re.compile(r"^\S+\.(pdf|docx?|xlsx?|pptx?|csv|zip|png|jpe?g|gif)$", re.IGNORECASE)


# ---------------------------------------------------------------- links

def check_html_link_text(article: Article, rule: Rule) -> Iterator[Finding]:
    """Link text must describe where it goes: no 'click here', bare URLs or file names.

    params: banned (link texts, case-insensitive), flag_bare_urls (default true),
            flag_file_names (default true).
    """
    p = rule.params
    banned = {t.strip().lower() for t in p.get("banned", [])}
    for a in article.soup.find_all("a", href=True):
        label = a.get_text(" ", strip=True)
        low = label.lower().rstrip(".")
        if not label:
            continue
        if low in banned:
            yield Finding.for_article(article, rule, snippet=f'<a> "{label}" → {a["href"]}')
        elif p.get("flag_bare_urls", True) and re.match(r"^(https?://|www\.)", low):
            yield Finding.for_article(article, rule, snippet=f'<a> "{label}"',
                                      message="Link text is a bare URL. Use a descriptive phrase instead.")
        elif p.get("flag_file_names", True) and FILE_NAME.match(label):
            yield Finding.for_article(article, rule, snippet=f'<a> "{label}"',
                                      message="Link text is a file name. Use a descriptive phrase instead.")


def _is_kb_or_catalog(href: str) -> bool:
    return bool(re.search(r"kb_view|kb_article|sysparm_article|sc_cat_item|sc_req|[?&]id=(kb_|sc_)", href, re.I))


def check_html_link_target(article: Article, rule: Rule) -> Iterator[Finding]:
    """Links to other pages open in a new window; same-page links don't.
    Portal pages (KB articles, catalog items) use relative links.

    params: portal_domains (hosts of the Service Portal and instance).
    """
    portal = {d.lower() for d in rule.params.get("portal_domains", [])}
    for a in article.soup.find_all("a", href=True):
        href = a["href"].strip()
        label = short(a.get_text(" ", strip=True), 60)
        target = (a.get("target") or "").lower()
        if href.lower().startswith(("mailto:", "tel:", "javascript:")) or not href:
            continue
        if href.startswith("#"):
            if target == "_blank":
                yield Finding.for_article(article, rule, snippet=f'<a> "{label}" → {href}',
                                          message="Links to a spot on the same page shouldn't open a new window. "
                                                  "Set the target to 'None (Use Implicit)'.")
            continue
        if target != "_blank":
            yield Finding.for_article(article, rule, snippet=f'<a> "{label}" → {short(href, 80)}',
                                      message="Links to other articles or websites open in a new window. "
                                              "Set the target to 'New Window (_blank)'.")
        host = (urlparse(href).hostname or "").lower()
        if host in portal and _is_kb_or_catalog(href):
            yield Finding.for_article(article, rule, snippet=f'<a> "{label}" → {short(href, 80)}',
                                      message="Links to KB articles and catalog pages use a relative URL "
                                              "(starting with /), not the full web address.")


def check_html_anchor_links(article: Article, rule: Rule) -> Iterator[Finding]:
    """Same-page links must point at something on the page, and 'Back to top' links
    must stay on the page (not jump to another article or an old version)."""
    soup = article.soup
    ids = {t.get("id") for t in soup.find_all(id=True)} | {t.get("name") for t in soup.find_all("a", attrs={"name": True})}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        label = a.get_text(" ", strip=True)
        if re.fullmatch(r"back to top\.?", label, re.I) and not href.startswith("#"):
            yield Finding.for_article(article, rule, snippet=f'<a> "{label}" → {short(href, 80)}',
                                      message="'Back to top' must link to the top of this page (#top), not to another page.")
        elif href.startswith("#") and href not in ("#", "#top") and unquote(href[1:]) not in ids:
            yield Finding.for_article(article, rule, snippet=f'<a> "{short(label, 60)}" → {href}',
                                      message=f"Nothing on the page has the id '{href[1:]}', so this link goes nowhere.")


# ---------------------------------------------------------------- images

def check_html_img_alt(article: Article, rule: Rule) -> Iterator[Finding]:
    """Every image needs alt text that isn't empty or a file name."""
    for img in article.soup.find_all("img"):
        alt = (img.get("alt") or "").strip()
        src = img.get("src", "")
        if not alt or re.fullmatch(r"[\w\-. ]+\.(png|jpe?g|gif|svg|webp)", alt, re.IGNORECASE):
            yield Finding.for_article(article, rule, snippet=f'<img src="{src[-60:]}" alt="{alt}">')


def check_html_img_format(article: Article, rule: Rule) -> Iterator[Finding]:
    """Images use an approved width and a 1px border.

    params: widths (allowed pixel widths), require_border (default true).
    """
    p = rule.params
    widths = set(p.get("widths", [150, 250, 500, 700]))
    allowed = ", ".join(f"{w}px" for w in sorted(widths))
    for img in article.soup.find_all("img"):
        src = img.get("src", "")[-60:]
        w = px(style_value(img, "width")) or px(img.get("width"))
        if w not in widths:
            yield Finding.for_article(article, rule, snippet=f'<img src="{src}" width={w or "not set"}>',
                                      message=f"Set the image width to one of: {allowed}.")
        if p.get("require_border", True):
            border = (style_value(img, "border") or "") + " " + (img.get("border") or "")
            if not re.search(r"\b1(px)?\b", border):
                yield Finding.for_article(article, rule, snippet=f'<img src="{src}">',
                                          message="Give the image a 1px border.")


# ---------------------------------------------------------------- tables

def check_html_tables(article: Article, rule: Rule) -> Iterator[Finding]:
    """Tables need a caption and header cells with a scope; width at most max_width.

    params: max_width (default 700), checks (subset of caption, headers, scope, width).
    """
    p = rule.params
    checks = set(p.get("checks", ["caption", "headers", "scope", "width"]))
    for n, table in enumerate(article.soup.find_all("table"), 1):
        cap = table.find("caption")
        name = f"table {n}" + (f' "{short(cap.get_text(" ", strip=True), 40)}"' if cap else "")
        ths = table.find_all("th")
        if "caption" in checks and (cap is None or not cap.get_text(strip=True)):
            yield Finding.for_article(article, rule, snippet=name, message="Add a caption to the table.")
        if "headers" in checks and not ths:
            yield Finding.for_article(article, rule, snippet=name,
                                      message="Use header cells (row or column headers) in the table.")
        if "scope" in checks and ths and any(not th.get("scope") for th in ths):
            yield Finding.for_article(article, rule, snippet=name,
                                      message="Set a scope (row or column) on every header cell.")
        if "width" in checks:
            w = px(style_value(table, "width")) or px(table.get("width"))
            if w and w > p.get("max_width", 700):
                yield Finding.for_article(article, rule, snippet=f"{name} width={w}px",
                                          message=f"Tables are at most {p.get('max_width', 700)}px wide.")


# ---------------------------------------------------------------- lists

# \s already matches non-breaking spaces (\xa0). Keep the alternatives from overlapping and
# use possessive quantifiers (*+): pasted Word content can end a list item with hundreds of
# non-breaking spaces, and overlapping alternatives make the regex take exponential time.
GAP = r"(?:</?(?:em|strong|b|i|span|u)\b[^>]*>|\s|&nbsp;)*+"
SPACED = re.compile(r"<br\s*/?>" + GAP + r"<br\s*/?>" + GAP + r"\Z", re.I)
TRAILING_BREAK = re.compile(r"(?:<br\s*/?>|&nbsp;|\xa0)" + GAP + r"\Z", re.I)


def _li_html(li: Tag) -> str:
    """Inner HTML of a list item without nested lists, trailing closing tags peeled."""
    parts = [str(c) for c in li.contents if not (isinstance(c, Tag) and c.name in ("ul", "ol"))]
    t = "".join(parts).rstrip()
    while True:
        t2 = re.sub(r"(?:</(?:em|strong|b|i|span|p|div)>|\s)++\Z", "", t)
        if t2 == t:
            return t
        t = t2


def check_html_lists(article: Article, rule: Rule) -> Iterator[Finding]:
    """Numbered steps: bold action verb, blank line between steps.
    Bullets: end with a period, one line each (no blank line between bullets).

    params: checks (subset of ol_bold_verb, ol_spacing, ul_period, ul_single_spaced).
    """
    checks = set(rule.params.get("checks", ["ol_bold_verb", "ol_spacing", "ul_period", "ul_single_spaced"]))
    for ol in article.soup.find_all("ol"):
        items = ol.find_all("li", recursive=False)
        for i, li in enumerate(items, 1):
            text = short(own_text(li), 70)
            if "ol_bold_verb" in checks:
                first = first_text_node(li)
                if first is not None and not has_ancestor(first, {"strong", "b"}, stop=li):
                    yield Finding.for_article(article, rule, snippet=f"step {i}: {text}",
                                              message="Bold the action verb at the start of each numbered step.")
            if "ol_spacing" in checks and i < len(items) and not SPACED.search(_li_html(li)):
                yield Finding.for_article(article, rule, snippet=f"step {i}: {text}",
                                          message="Separate numbered steps with a blank line.")
    for ul in article.soup.find_all("ul"):
        for li in ul.find_all("li", recursive=False):
            text = own_text(li)
            if not text:
                continue
            has_nested = li.find(["ul", "ol"]) is not None
            if "ul_period" in checks:
                end = text.rstrip("'\"’”)")
                if not (end.endswith((".", "?", "!")) or (has_nested and end.endswith(":"))):
                    yield Finding.for_article(article, rule, snippet=f"• {short(text, 70)}",
                                              message="End every bullet with a period, even short phrases.")
            if "ul_single_spaced" in checks:
                if TRAILING_BREAK.search(_li_html(li)) or any(
                        isinstance(c, Tag) and c.name == "p" for c in li.children):
                    yield Finding.for_article(article, rule, snippet=f"• {short(text, 70)}",
                                              message="Bullets are single-spaced: remove the blank line after this bullet.")


# ---------------------------------------------------------------- notes

NOTE = re.compile(r"\bNote\s*:", re.I)


def check_note_format(article: Article, rule: Rule) -> Iterator[Finding]:
    """'Note:' in bold italic, followed by an italic sentence."""
    for s in article.soup.find_all(string=NOTE):
        block = next((p for p in s.parents if isinstance(p, Tag) and p.name in ("p", "li", "div", "td")), None)
        context = short(block.get_text(" ", strip=True) if block else str(s), 90)
        if not (has_ancestor(s, {"strong", "b"}) and has_ancestor(s, {"em", "i"})):
            yield Finding.for_article(article, rule, snippet=context,
                                      message="Set 'Note:' in bold italic.")
            continue
        if block is None:
            continue
        after = False
        for node in block.descendants:
            if node is s:
                after = True
                continue
            if after and isinstance(node, NavigableString) and node.strip(" \n\xa0") \
                    and not has_ancestor(node, {"em", "i"}, stop=None):
                yield Finding.for_article(article, rule, snippet=context,
                                          message="Italicize the sentence that follows 'Note:'.")
                break


def check_note_count(article: Article, rule: Rule) -> Iterator[Finding]:
    """Use notes sparingly. params: max (default 2)."""
    limit = rule.params.get("max", 2)
    count = len(article.soup.find_all(string=NOTE))
    if count > limit:
        yield Finding.for_article(article, rule, snippet=f"{count} notes",
                                  message=f"This article has {count} notes. With more than {limit}, "
                                          "consider restructuring the content instead.")
