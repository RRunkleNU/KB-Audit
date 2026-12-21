from pathlib import Path

import pytest

from kbaudit import engine
from kbaudit.models import Article, Rule

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"


@pytest.fixture(scope="session")
def rules() -> list[Rule]:
    return engine.load_rules(ROOT / "rules" / "style_rules.yaml")


@pytest.fixture(scope="session")
def rules_by_id(rules) -> dict[str, Rule]:
    return {r.id: r for r in rules}


def make_article(body: str = "<p>Text.</p>", title: str = "How do I test?") -> Article:
    return Article(number="KB0099999", short_description=title, text=body, kb_knowledge_base="Test KB")


def run(rule: Rule, article: Article):
    return list(engine.CHECKS[rule.type](article, rule))
