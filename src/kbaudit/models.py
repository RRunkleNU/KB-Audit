"""Data model shared by every source, the rules engine and every reporter."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property

from bs4 import BeautifulSoup


@dataclass
class Article:
    """One knowledge article. Field names follow the kb_knowledge table."""

    number: str
    short_description: str
    text: str  # article body as HTML
    kb_knowledge_base: str = ""
    kb_category: str = ""
    workflow_state: str = ""
    sys_updated_on: str = ""
    author: str = ""
    sys_id: str = ""
    url: str = ""  # link to the article, filled in by the source
    keywords: str | None = None  # kb_knowledge.meta; None when the source doesn't provide it
    notes: str | None = None  # kb_knowledge.description (the form's "Notes" field); None if not provided

    @property
    def title(self) -> str:
        return self.short_description

    @cached_property
    def soup(self) -> BeautifulSoup:
        return BeautifulSoup(self.text or "", "html.parser")

    @cached_property
    def plain_text(self) -> str:
        """Visible body text, one block element per line."""
        from kbaudit.checks.common import visible_text  # local import avoids a cycle

        return visible_text(self.text or "")


@dataclass
class Finding:
    """One rule violation in one article."""

    article_number: str
    title: str
    kb: str
    rule_id: str
    severity: str
    message: str
    snippet: str = ""
    link: str = ""

    @classmethod
    def for_article(cls, article: Article, rule: "Rule", snippet: str = "", message: str = "") -> "Finding":
        return cls(
            article_number=article.number,
            title=article.title,
            kb=article.kb_knowledge_base,
            rule_id=rule.id,
            severity=rule.severity,
            message=message or rule.description,
            snippet=snippet,
            link=article.url,
        )


SEVERITIES = ("error", "warning", "info")


@dataclass
class Rule:
    """One rule loaded from rules/style_rules.yaml."""

    id: str
    description: str
    severity: str
    type: str
    params: dict = field(default_factory=dict)
    enabled: bool = True
    guide: str = ""  # where the rule comes from in docs/style_guide.md

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"Rule {self.id}: severity must be one of {SEVERITIES}, got {self.severity!r}")
