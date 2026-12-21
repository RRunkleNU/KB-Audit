"""End-to-end: local source -> rules -> CSV, against samples/."""

import csv
from collections import Counter

from kbaudit import cli, engine
from kbaudit.sources import local_source
from conftest import SAMPLES


def test_local_source_reads_metadata():
    articles = {a.number: a for a in local_source.load(SAMPLES)}
    assert set(articles) == {"KB0000001", "KB0000002", "KB0000003", "KB0000004"}
    assert articles["KB0000001"].keywords.startswith("email, phone")
    assert articles["KB0000002"].keywords is None  # no keywords tag: rule is skipped
    a = articles["KB0000003"]
    assert a.title == "FAQ: Husky Card"
    assert a.kb_knowledge_base == "Husky Card Services"
    assert a.workflow_state == "published"
    assert "<h2>" in a.text and "<title>" not in a.text
    assert a.url.startswith("file:")


def test_local_source_filters_by_kb():
    articles = local_source.load(SAMPLES, kb="husky card services")
    assert [a.number for a in articles] == ["KB0000003"]


def test_local_source_falls_back_to_filename_and_h1(tmp_path):
    (tmp_path / "loose.html").write_text("<h1>What is Canvas?</h1><p>Text.</p>", encoding="utf-8")
    [a] = local_source.load(tmp_path)
    assert a.number == "loose"
    assert a.title == "What is Canvas?"


def test_samples_expected_findings(rules):
    findings = engine.audit(local_source.load(SAMPLES), rules)
    counts = Counter((f.article_number, f.rule_id) for f in findings)
    assert counts == {
        ("KB0000002", "first-person"): 3,       # We, Our, I (not I-9 or US)
        ("KB0000002", "glossary-terms"): 6,     # E-mail + Office 365 in title; login to, Office 365, dropdown, Help Desk
        ("KB0000002", "click-select"): 1,
        ("KB0000002", "title-format"): 1,
        ("KB0000002", "link-text"): 2,          # click here + bare URL
        ("KB0000002", "link-target"): 2,        # neither link opens in a new window
        ("KB0000002", "image-alt-text"): 2,     # missing + file name
        ("KB0000002", "image-format"): 4,       # 2 images: no width, no border
        ("KB0000002", "lists"): 5,              # 3 steps without bold verb, 2 without blank line
        ("KB0000003", "link-text"): 1,          # "here"
        ("KB0000003", "link-target"): 2,
    }


def test_compliant_samples_have_no_findings(rules):
    """KB0000001 and the long KB0000004 follow every rule: guards against false positives."""
    findings = engine.audit(local_source.load(SAMPLES), rules)
    assert [f for f in findings if f.article_number in ("KB0000001", "KB0000004")] == []


def test_cli_writes_csv(tmp_path, capsys):
    out = tmp_path / "findings.csv"
    assert cli.main(["--source", "local", "--path", str(SAMPLES), "--csv", str(out)]) == 0
    with out.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 29
    assert set(rows[0]) == {"article_number", "title", "kb", "rule_id", "severity", "message", "snippet", "link"}
    assert "Audited 4 article(s)" in capsys.readouterr().out


def test_cli_kb_filter(tmp_path):
    out = tmp_path / "f.csv"
    cli.main(["--path", str(SAMPLES), "--kb", "Husky Card Services", "--csv", str(out)])
    with out.open(encoding="utf-8-sig", newline="") as f:
        assert {r["article_number"] for r in csv.DictReader(f)} == {"KB0000003"}


def test_cli_rejects_unbuilt_sources():
    assert cli.main(["--source", "api"]) == 2
