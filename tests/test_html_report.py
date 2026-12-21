"""HTML report: data shape, safe embedding, and the CLI's --out option."""

import json
import re

from kbaudit import cli, engine
from kbaudit.models import Article, Finding
from kbaudit.reporters import html_reporter
from conftest import SAMPLES


def embedded_data(html: str) -> dict:
    m = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
    assert m, "data block missing"
    return json.loads(m.group(1))


def sample_audit():
    from kbaudit.sources import local_source

    rules = engine.load_rules()
    articles = local_source.load(SAMPLES)
    return articles, engine.audit(articles, rules), rules


def test_build_data_shape():
    articles, findings, rules = sample_audit()
    data = html_reporter.build_data(articles, findings, rules, engine.load_manual_checks(), source="test")
    assert data["meta"]["articleCount"] == 4
    assert len(data["articles"]) == 4
    assert sum(len(a["f"]) for a in data["articles"]) == len(findings)
    assert {"IT Services", "Husky Card Services"} <= set(data["kbs"])
    assert len(data["manual"]) == 13
    # each finding: [rule index, message index, snippet]
    a2 = next(a for a in data["articles"] if a["n"] == "KB0000002")
    rule_ids = {data["rules"][f[0]]["id"] for f in a2["f"]}
    assert {"first-person", "link-text", "image-alt-text"} <= rule_ids
    assert all(isinstance(data["messages"][f[1]], str) for f in a2["f"])
    # clean articles are included with no findings
    assert next(a for a in data["articles"] if a["n"] == "KB0000001")["f"] == []


def test_messages_are_stored_once():
    articles, findings, rules = sample_audit()
    data = html_reporter.build_data(articles, findings, rules)
    assert len(data["messages"]) == len(set(data["messages"])) < len(findings)


def test_article_text_cannot_break_out_of_the_data_block():
    rule = engine.load_rules()[0]
    evil = '</script><script>alert(1)</script><!--'
    art = Article(number="KB1", short_description=evil, text="<p>x</p>", kb_knowledge_base="KB")
    f = Finding.for_article(art, rule, snippet=evil)
    html = html_reporter.render(html_reporter.build_data([art], [f], [rule]))
    assert "alert(1)</script>" not in html
    assert html.count("</script>") == 2  # the data block and the page script only
    data = embedded_data(html)
    assert data["articles"][0]["t"] == evil  # round-trips exactly
    assert data["articles"][0]["f"][0][2] == evil


def test_long_snippets_are_trimmed():
    rule = engine.load_rules()[0]
    art = Article(number="KB1", short_description="t", text="<p>x</p>")
    f = Finding.for_article(art, rule, snippet="x" * 1000)
    data = html_reporter.build_data([art], [f], [rule])
    assert len(data["articles"][0]["f"][0][2]) == html_reporter.SNIPPET_LIMIT


def test_page_has_filters_and_title():
    articles, findings, rules = sample_audit()
    html = html_reporter.render(html_reporter.build_data(articles, findings, rules), title="KB style audit")
    for needle in ('id="f-kb"', 'id="f-rule"', 'id="f-error"', 'id="f-q"', 'id="download-csv"', "<title>KB style audit</title>"):
        assert needle in html
    # a form control with id "reset" would hide form.reset() and break the Reset button
    assert 'id="reset"' not in html


def test_cli_writes_html_and_csv(tmp_path):
    out, csv_out = tmp_path / "report.html", tmp_path / "f.csv"
    assert cli.main(["--path", str(SAMPLES), "--out", str(out), "--csv", str(csv_out)]) == 0
    data = embedded_data(out.read_text(encoding="utf-8"))
    assert data["meta"]["articleCount"] == 4
    assert "local files" in data["meta"]["source"]
    assert csv_out.exists()


def test_cli_html_respects_kb_filter(tmp_path):
    out = tmp_path / "report.html"
    cli.main(["--path", str(SAMPLES), "--kb", "Husky Card Services", "--out", str(out)])
    data = embedded_data(out.read_text(encoding="utf-8"))
    assert [a["n"] for a in data["articles"]] == ["KB0000003"]
