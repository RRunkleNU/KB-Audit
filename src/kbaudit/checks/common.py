"""Helpers shared by the check modules."""

from __future__ import annotations

import re
from collections.abc import Iterable

from bs4 import BeautifulSoup, NavigableString, Tag

SNIPPET_RADIUS = 40

BLOCK_TAGS = {
    "p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "table", "tr", "td", "th",
    "caption", "hr", "br", "blockquote", "pre", "section", "article", "dd", "dt", "dl",
    "figure", "figcaption", "header", "footer", "thead", "tbody",
}


def visible_text(node: Tag | str) -> str:
    """Readable text: one line per block element, inline tags joined without breaks."""
    soup = BeautifulSoup(str(node), "html.parser") if not isinstance(node, BeautifulSoup) else node
    soup = BeautifulSoup(str(soup), "html.parser")  # work on a copy
    for t in soup(["script", "style"]):
        t.decompose()
    for t in soup.find_all(BLOCK_TAGS):
        t.insert_before("\n")
        t.insert_after("\n")
    text = soup.get_text().replace("\xa0", " ")
    lines = (re.sub(r"[ \t\r\f\v]+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def own_text(li: Tag) -> str:
    """Text of a list item without any lists nested inside it."""
    clone = BeautifulSoup(str(li), "html.parser")
    for nested in clone.find_all(["ul", "ol"]):
        nested.extract()
    return re.sub(r"\s+", " ", clone.get_text(" ").replace("\xa0", " ")).strip()


def snippet(text: str, start: int, end: int, radius: int = SNIPPET_RADIUS) -> str:
    """The match with some context on each side, on one line."""
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    out = text[left:right].replace("\n", " ")
    return ("…" if left > 0 else "") + out + ("…" if right < len(text) else "")


def short(text: str, limit: int = 100) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


def mask(text: str, phrases: Iterable[str]) -> str:
    """Blank out allowed phrases (same length, so match positions stay valid)."""
    for phrase in sorted(phrases, key=len, reverse=True):
        text = re.sub(re.escape(phrase), lambda m: " " * len(m.group()), text, flags=re.IGNORECASE)
    return text


def flags(params: dict, case_sensitive: bool | None = None) -> int:
    cs = params.get("case_sensitive", False) if case_sensitive is None else case_sensitive
    f = 0 if cs else re.IGNORECASE
    if params.get("multiline"):
        f |= re.MULTILINE
    return f


def has_ancestor(node, names: set[str], stop: Tag | None = None) -> bool:
    for parent in node.parents:
        if parent is stop:
            return False
        if isinstance(parent, Tag) and parent.name in names:
            return True
    return False


def first_text_node(tag: Tag) -> NavigableString | None:
    for s in tag.descendants:
        if isinstance(s, NavigableString) and s.strip(" \n\t\xa0"):
            return s
    return None


def px(value: str | None) -> int | None:
    """'500', '500px' or 'width: 500px' -> 500. Percentages and other units -> None."""
    if not value:
        return None
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(px)?\s*", value)
    return int(float(m.group(1))) if m else None


def style_value(tag: Tag, prop: str) -> str | None:
    m = re.search(rf"(?:^|;)\s*{re.escape(prop)}\s*:\s*([^;]+)", tag.get("style", ""), re.IGNORECASE)
    return m.group(1).strip() if m else None
