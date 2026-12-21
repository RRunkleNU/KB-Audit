"""Reads articles from local HTML files (used for testing and offline checks).

Each file is one article. Metadata comes from <meta> tags in the file's <head>:

    <title>How do I reset my password?</title>
    <meta name="number" content="KB0012345">
    <meta name="kb_knowledge_base" content="IT Services">
    <meta name="kb_category" content="Accounts">
    <meta name="workflow_state" content="published">
    <meta name="keywords" content="password, reset, Northeastern_login">
    <meta name="notes" content="https://example.edu/page">

The article body is the contents of <body> (or the whole file if there is no <body>).
Missing number falls back to the file name; missing title falls back to the first <h1>.
"""

from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup

from kbaudit.models import Article

META_FIELDS = (
    "number",
    "kb_knowledge_base",
    "kb_category",
    "workflow_state",
    "sys_updated_on",
    "author",
    "sys_id",
    "url",
    "keywords",
    "notes",
)


def load_file(path: Path) -> Article:
    html = path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")

    meta = {}
    for tag in soup.find_all("meta"):
        name = tag.get("name")
        if name in META_FIELDS:
            meta[name] = tag.get("content", "").strip()

    title = soup.title.get_text(strip=True) if soup.title else ""
    body = soup.body
    if body is not None:
        text = body.decode_contents()
    else:
        for tag in soup.find_all(["head", "title", "meta"]):
            tag.decompose()
        text = str(soup)

    if not title:
        h1 = BeautifulSoup(text, "html.parser").find("h1")
        title = h1.get_text(strip=True) if h1 else ""

    return Article(
        number=meta.pop("number", "") or path.stem,
        short_description=title,
        text=text.strip(),
        url=meta.pop("url", "") or path.resolve().as_uri(),
        **meta,
    )


def load(folder: str | Path, kb: str | None = None) -> list[Article]:
    """Load every *.html file in folder (recursively), optionally keeping one KB only."""
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"Samples folder not found: {folder}")
    articles = [load_file(p) for p in sorted(folder.rglob("*.html"))]
    if kb:
        wanted = kb.strip().lower()
        articles = [a for a in articles if a.kb_knowledge_base.lower() == wanted or a.sys_id.lower() == wanted]
    return articles
