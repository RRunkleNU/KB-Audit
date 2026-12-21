"""One block of tests per rule type."""

import pytest

from kbaudit import engine
from kbaudit.models import Rule
from conftest import make_article, run


# ---------------------------------------------------------------- regex (forbid)

@pytest.mark.parametrize("body", [
    "<p>We recommend this.</p>",
    "<p>Contact our team.</p>",
    "<p>Let us know.</p>",
    "<p>If I can help, ask.</p>",
    "<p>I'm here to help.</p>",
    "<p>We're open now.</p>",
])
def test_first_person_flags(rules_by_id, body):
    assert run(rules_by_id["first-person"], make_article(body))


@pytest.mark.parametrize("body", [
    "<p>You can sign in.</p>",
    "<p>Submit your I-9 and I-20 forms.</p>",
    "<p>Open to US residents.</p>",
    "<p>The We Care team can help.</p>",
    "<p>Answer the questions in the wizard.</p>",  # 'us' inside a word
    "<h2>How do I replace a lost card?</h2>",      # question heading in reader's words
])
def test_first_person_allows(rules_by_id, body):
    assert run(rules_by_id["first-person"], make_article(body)) == []


def test_regex_snippet_shows_context(rules_by_id):
    [finding] = run(rules_by_id["first-person"], make_article("<p>Please contact our office for details.</p>"))
    assert "our office" in finding.snippet
    assert finding.rule_id == "first-person"
    assert finding.severity == "error"


# ---------------------------------------------------------------- regex (require)

@pytest.mark.parametrize("title,ok", [
    ("How do I reset my password?", True),
    ("FAQ: VPN and Remote Access", True),
    ("What is Canvas?", True),
    ("How do I reset my password", False),  # missing question mark
    ("Resetting your password", False),
    ("faq: vpn", False),
])
def test_title_format(rules_by_id, title, ok):
    findings = run(rules_by_id["title-format"], make_article(title=title))
    assert (findings == []) is ok


# ---------------------------------------------------------------- preferred_terms

@pytest.mark.parametrize("text,right", [
    ("Check your e-mail.", "email"),
    ("Open Office 365.", "Microsoft 365"),
    ("Sign in to O365.", "Microsoft 365"),
    ("Call the Help Desk.", "IT Service Desk"),
    ("Pick from the dropdown.", "drop-down"),
    ("Please login to Canvas.", "log in to"),
    ("Learn about cyber security.", "cybersecurity"),
    ("Students at NEU can apply.", "Northeastern"),
])
def test_preferred_terms_flags(rules_by_id, text, right):
    [finding] = run(rules_by_id["preferred-terms"], make_article(f"<p>{text}</p>"))
    assert right in finding.message


def test_preferred_terms_checks_title(rules_by_id):
    findings = run(rules_by_id["preferred-terms"], make_article(title="How do I set up e-mail?"))
    assert len(findings) == 1


def test_preferred_terms_allows_correct_terms(rules_by_id):
    body = "<p>Log in to Microsoft 365 email. Contact the IT Service Desk. Use the drop-down. Read about cybersecurity.</p>"
    assert run(rules_by_id["preferred-terms"], make_article(body)) == []


# ---------------------------------------------------------------- html_link_text

@pytest.mark.parametrize("label", ["click here", "Click Here", "here", "this link", "read more."])
def test_link_text_flags_vague_labels(rules_by_id, label):
    assert run(rules_by_id["link-text"], make_article(f'<p><a href="https://x.edu">{label}</a></p>'))


def test_link_text_flags_bare_url(rules_by_id):
    [f] = run(rules_by_id["link-text"], make_article('<a href="https://x.edu">https://x.edu</a>'))
    assert "bare URL" in f.message


def test_link_text_allows_descriptive(rules_by_id):
    body = '<p>See <a href="https://x.edu">how to reset your password</a>. Click the button here.</p>'
    assert run(rules_by_id["link-text"], make_article(body)) == []


# ---------------------------------------------------------------- html_img_alt

@pytest.mark.parametrize("img,flagged", [
    ('<img src="a.png" alt="Sign-in page">', False),
    ('<img src="a.png">', True),
    ('<img src="a.png" alt="">', True),
    ('<img src="a.png" alt="   ">', True),
    ('<img src="a.png" alt="Screenshot 2024.png">', True),
])
def test_img_alt(rules_by_id, img, flagged):
    assert bool(run(rules_by_id["image-alt-text"], make_article(img))) is flagged


# ---------------------------------------------------------------- engine

def test_unknown_rule_type_is_skipped_with_warning():
    rule = Rule(id="future", description="later", severity="info", type="ai_tone")
    with pytest.warns(UserWarning, match="not implemented"):
        assert engine.audit([make_article()], [rule]) == []


def test_disabled_rule_is_skipped(rules_by_id):
    r = rules_by_id["first-person"]
    off = Rule(id=r.id, description=r.description, severity=r.severity, type=r.type, params=r.params, enabled=False)
    assert engine.audit([make_article("<p>We can help.</p>")], [off]) == []


def test_bad_severity_rejected():
    with pytest.raises(ValueError):
        Rule(id="x", description="x", severity="critical", type="regex")


def test_rules_file_uses_only_known_types(rules):
    assert {r.type for r in rules} <= set(engine.CHECKS)
