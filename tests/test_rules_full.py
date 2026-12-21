"""Tests for the step 2 rules: one block per rule type, with passing and failing cases."""

import pytest

from conftest import make_article, run


def flagged(rule, body, title="How do I test?", **kw):
    article = make_article(body, title)
    for k, v in kw.items():
        setattr(article, k, v)
    return run(rule, article)


# ---------------------------------------------------------------- regex: time, phone, steps, menus, quotes

@pytest.mark.parametrize("rule_id,text,bad", [
    ("time-on-the-hour", "Opens at 9:00 a.m.", True),
    ("time-on-the-hour", "Opens at 9 a.m.", False),
    ("time-on-the-hour", "Opens at 9:30 a.m.", False),
    ("time-am-pm", "Opens at 9 am.", True),
    ("time-am-pm", "Opens at 9AM today.", True),
    ("time-am-pm", "Opens at 9 A.M. today.", True),
    ("time-am-pm", "Opens at 9a.m. today.", True),
    ("time-am-pm", "Opens at 9:45 p.m. today.", False),
    ("time-am-pm", "Opens at 9 a.m. today.", False),
    ("time-separator", "Opens at 9.45 a.m.", True),
    ("time-separator", "Opens at 9:45 a.m.", False),
    ("time-zone", "Opens at 9 a.m. EST.", True),
    ("time-zone", "Opens at 9 a.m. Eastern Time.", True),
    ("time-zone", "Opens at 9 a.m. ET.", False),
    ("phone-format", "Call 617-373-4357.", True),
    ("phone-format", "Call (617) 373-4357.", True),
    ("phone-format", "Call 617 373 4357.", True),
    ("phone-format", "Call 617.373.4357.", False),
    ("phone-format", "Version 1.617.373 is out.", False),
    ("menu-paths", "Go to Mail -> Add Account.", True),
    ("menu-paths", "Go to Mail → Add Account.", True),
    ("menu-paths", "Go to Mail > Add Account.", False),
    ("ui-text-quotes", 'Select "Search for Duplicates".', True),
    ("ui-text-quotes", "Select 'Search for Duplicates'.", False),
    ("ui-text-quotes", 'Select "Save".', False),  # one word doesn't need quotes
])
def test_regex_rules(rules_by_id, rule_id, text, bad):
    assert bool(flagged(rules_by_id[rule_id], f"<p>{text}</p>")) is bad


@pytest.mark.parametrize("body,bad", [
    ("<p>Step 1: Open the app.</p>", True),
    ("<p>1. Open the app.</p>", True),
    ("<ol><li>Open the app.</li></ol>", False),
    ("<p>Version 2.0 is out.</p>", False),
])
def test_typed_step_numbers(rules_by_id, body, bad):
    assert bool(flagged(rules_by_id["typed-step-numbers"], body)) is bad


def test_first_person_allows_reader_questions(rules_by_id):
    assert flagged(rules_by_id["first-person"], "<p>Can I use my phone? What can I do next?</p>") == []


# ---------------------------------------------------------------- preferred_terms (glossary)

@pytest.mark.parametrize("text,right", [
    ("Use your cell phone.", "cellphone"),
    ("Approve the Duo push.", "MFA"),
    ("Set up multifactor authentication.", "MFA"),
    ("Connect to Eduroam.", "eduroam"),
    ("Check your Internet connection.", "internet"),
    ("Connect to NUWave.", "NUwave"),
    ("Save it to the Q drive.", "Q: drive"),
    ("You can setup the printer.", "set up"),
    ("Finish the account set up first.", "setup"),
    ("Register for the semester.", "term"),
    ("Visit the web site.", "website"),
    ("You must login with your username.", "log in"),
])
def test_glossary_flags(rules_by_id, text, right):
    [f] = flagged(rules_by_id["glossary-terms"], f"<p>{text}</p>")
    assert right in f.message


@pytest.mark.parametrize("text", [
    "Open the Duo Mobile app.",
    "Set up multifactor authentication (MFA) on your phone.",
    "Connect to eduroam.",
    "Internet access is included.",  # sentence start
    "Save it to the Q: drive.",
    "Set up your printer. The setup takes a minute.",
    "Apply to Semester In Spain.",
    "Log in to the Student Hub with your Northeastern login.",
])
def test_glossary_allows(rules_by_id, text):
    assert flagged(rules_by_id["glossary-terms"], f"<p>{text}</p>") == []


@pytest.mark.parametrize("text,bad", [
    ("Click 'Save'.", True),
    ("Right-click the file.", False),
    ("Hold Ctrl+click to select more.", False),
    ("Select 'Save'.", False),
])
def test_click_select(rules_by_id, text, bad):
    assert bool(flagged(rules_by_id["click-select"], f"<p>{text}</p>")) is bad


def test_terms_match_across_inline_tags(rules_by_id):
    """'Help <strong>Desk</strong>' is one phrase to a reader."""
    assert flagged(rules_by_id["glossary-terms"], "<p>Call the Help <strong>Desk</strong>.</p>")


# ---------------------------------------------------------------- first_reference

@pytest.mark.parametrize("text,bad", [
    ("ITS supports this. IT Services runs it.", True),
    ("IT Services (ITS) supports this. ITS runs it.", False),
    ("Open Teams.", True),
    ("Open Microsoft Teams. Then open Teams again.", False),
    ("Book a room in Microsoft Teams Rooms.", False),
])
def test_first_reference(rules_by_id, text, bad):
    assert bool(flagged(rules_by_id["first-reference"], f"<p>{text}</p>")) is bad


# ---------------------------------------------------------------- acronyms

@pytest.mark.parametrize("text,bad", [
    ("Contact COE for help.", True),
    ("Contact the College of Engineering (COE). COE can help.", False),
    ("COE (College of Engineering) can help.", False),
    ("COE can help. The College of Engineering (COE) is open.", True),  # used before spelled out
    ("Use the VPN and MFA.", False),          # known acronyms
    ("Only ACTIVE students. Active means enrolled.", False),  # emphasis, not an acronym
    ("Open the PDFs.", False),
])
def test_acronyms(rules_by_id, text, bad):
    assert bool(flagged(rules_by_id["acronyms"], f"<p>{text}</p>")) is bad


# ---------------------------------------------------------------- headings

@pytest.mark.parametrize("heading,bad", [
    ("<h2>Add account to Outlook for Mac</h2>", False),
    ("<h2>Adding account to Outlook</h2>", True),            # gerund
    ("<h2>Add Account To Your New Device</h2>", True),        # title case
    ("<h2>Connect to Microsoft Teams Rooms</h2>", False),     # proper nouns
    ("<h2>Select 'Search For Duplicates'</h2>", False),       # quoted UI text
    ("<h2>Training resources</h2>", False),                  # noun, not a gerund
    ("<h2>How do I reset my password?</h2>", False),         # question heading
    ("<h4>Install the app</h4>", True),                      # level not allowed
    ("<h1>Install the app</h1>", True),
])
def test_headings(rules_by_id, heading, bad):
    assert bool(flagged(rules_by_id["headings"], heading)) is bad


def test_h3_before_h2(rules_by_id):
    [f] = flagged(rules_by_id["headings"], "<h3>Install the app</h3><h2>Connect</h2>")
    assert "before any section" in f.message


# ---------------------------------------------------------------- structure

def test_structure_ok(rules_by_id):
    body = "<p>Intro.</p><hr><h2>Install</h2><p>Text.</p><hr><h2>Connect</h2><p>Text.</p>"
    assert flagged(rules_by_id["structure"], body) == []


def test_structure_tolerates_editor_spacers(rules_by_id):
    body = "<p>Intro.</p><hr></div><div><p>&nbsp;</p><h2>Install</h2><p>Text.</p>"
    assert flagged(rules_by_id["structure"], body) == []


def test_structure_missing_intro(rules_by_id):
    msgs = [f.message for f in flagged(rules_by_id["structure"], "<h2>Install</h2><p>Text.</p><p>More.</p>")]
    assert any("intro" in m for m in msgs)


def test_structure_missing_hr(rules_by_id):
    msgs = [f.message for f in flagged(rules_by_id["structure"],
                                       "<p>Intro.</p><h2>Install</h2><p>Text.</p><h2>Connect</h2><p>Text.</p>")]
    assert sum("Heading 2" in m for m in msgs) == 2
    assert any("after the intro" in m for m in msgs)


# ---------------------------------------------------------------- long_article

def long_body(toc=True, back=True, sections=3):
    parts = ["<p id='top'>Intro.</p><hr>"]
    if toc:
        parts.append("<p>Table of contents</p><ul><li><a href='#a'>A.</a></li><li><a href='#b'>B.</a></li></ul><hr>")
    for n in range(sections):
        parts.append(f"<h2 id='s{n}'>Section {n}</h2><p>Text.</p>")
        if back:
            parts.append("<p><a href='#top'>Back to top</a></p>")
        parts.append("<hr>")
    return "".join(parts)


def test_long_article_ok(rules_by_id):
    assert flagged(rules_by_id["long-article"], long_body()) == []


def test_long_article_missing_toc_and_back_to_top(rules_by_id):
    msgs = [f.message for f in flagged(rules_by_id["long-article"], long_body(toc=False, back=False))]
    assert sum("table of contents" in m for m in msgs) == 1
    assert sum("Back to top" in m for m in msgs) == 3


def test_short_article_needs_no_toc(rules_by_id):
    assert flagged(rules_by_id["long-article"], long_body(toc=False, back=False, sections=2)) == []


# ---------------------------------------------------------------- anchor links

@pytest.mark.parametrize("body,bad", [
    ("<p id='top'>Intro</p><a href='#top'>Back to top</a>", False),
    ("<a href='#top'>Back to top</a>", False),  # #top always scrolls to the top
    ("<a href='/kb_view.do?sysparm_article=KB1&sysparm_version=0.03#top'>Back to top</a>", True),
    ("<a href='#missing'>Jump</a>", True),
    ("<h2 id='install'>Install</h2><a href='#install'>Install</a>", False),
])
def test_anchor_links(rules_by_id, body, bad):
    assert bool(flagged(rules_by_id["anchor-links"], body)) is bad


# ---------------------------------------------------------------- link target + link text

@pytest.mark.parametrize("link,bad", [
    ('<a href="https://x.edu" target="_blank">site</a>', False),
    ('<a href="https://x.edu">site</a>', True),
    ('<a href="#a" target="_blank">jump</a>', True),
    ('<a href="#a">jump</a>', False),
    ('<a href="mailto:help@x.edu">email</a>', False),
    ('<a href="https://service.northeastern.edu/tech?id=kb_article&sysparm_article=KB1" target="_blank">article</a>', True),
    ('<a href="/kb_view.do?sysparm_article=KB1" target="_blank">article</a>', False),
])
def test_link_target(rules_by_id, link, bad):
    assert bool(flagged(rules_by_id["link-target"], f"<p>{link}</p>")) is bad


def test_link_text_flags_file_name(rules_by_id):
    [f] = flagged(rules_by_id["link-text"], '<a href="/a.pdf">guide.pdf</a>')
    assert "file name" in f.message


# ---------------------------------------------------------------- lists

def test_lists_ok(rules_by_id):
    body = ("<ol><li><strong>Open</strong> it.<br><br></li><li><strong>Close</strong> it.</li></ol>"
            "<ul><li>One.</li><li>Two.</li></ul>")
    assert flagged(rules_by_id["lists"], body) == []


def test_lists_spacing_inside_inline_tags(rules_by_id):
    body = "<ol><li><strong>Open</strong> it.<em><br><br></em></li><li><strong>Close</strong> it.</li></ol>"
    assert flagged(rules_by_id["lists"], body) == []


@pytest.mark.parametrize("body,expected", [
    ("<ol><li>Open it.<br><br></li><li><strong>Close</strong> it.</li></ol>", "Bold the action verb"),
    ("<ol><li><strong>Open</strong> it.</li><li><strong>Close</strong> it.</li></ol>", "blank line"),
    ("<ul><li>One</li></ul>", "period"),
    ("<ul><li>One.<br><br></li><li>Two.</li></ul>", "single-spaced"),
    ("<ul><li><p>One.</p></li></ul>", "single-spaced"),
])
def test_lists_flags(rules_by_id, body, expected):
    msgs = [f.message for f in flagged(rules_by_id["lists"], body)]
    assert any(expected in m for m in msgs), msgs


def test_bullet_with_nested_list_may_end_in_colon(rules_by_id):
    assert flagged(rules_by_id["lists"], "<ul><li>Options:<ul><li>One.</li></ul></li></ul>") == []


# ---------------------------------------------------------------- tables

def test_table_ok(rules_by_id):
    body = "<table><caption>Hours</caption><tr><th scope='col'>Day</th></tr><tr><td>Mon</td></tr></table>"
    assert flagged(rules_by_id["table-accessibility"], body) == []


def test_table_missing_everything(rules_by_id):
    msgs = [f.message for f in flagged(rules_by_id["table-accessibility"], "<table><tr><td>x</td></tr></table>")]
    assert any("caption" in m for m in msgs) and any("header cells" in m for m in msgs)


def test_table_header_without_scope(rules_by_id):
    [f] = flagged(rules_by_id["table-accessibility"], "<table><caption>c</caption><tr><th>Day</th></tr></table>")
    assert "scope" in f.message


def test_table_width(rules_by_id):
    assert flagged(rules_by_id["table-width"], "<table style='width: 900px'><tr><td>x</td></tr></table>")
    assert not flagged(rules_by_id["table-width"], "<table width='700'><tr><td>x</td></tr></table>")


# ---------------------------------------------------------------- images

@pytest.mark.parametrize("img,count", [
    ('<img src="a.png" alt="x" width="500" style="border: 1px solid #000">', 0),
    ('<img src="a.png" alt="x" style="width: 250px; border: 1px solid black">', 0),
    ('<img src="a.png" alt="x" width="600" style="border: 1px solid #000">', 1),  # width not approved
    ('<img src="a.png" alt="x" width="500">', 1),                                # no border
    ('<img src="a.png" alt="x">', 2),
])
def test_image_format(rules_by_id, img, count):
    assert len(flagged(rules_by_id["image-format"], img)) == count


# ---------------------------------------------------------------- notes

@pytest.mark.parametrize("body,bad", [
    ("<p><strong><em>Note:</em></strong><em> Save first.</em></p>", False),
    ("<p><em><strong>Note:</strong> Save first.</em></p>", False),
    ("<p><strong>Note:</strong> Save first.</p>", True),
    ("<p><strong><em>Note:</em></strong> Save first.</p>", True),
    ("<p>Note: Save first.</p>", True),
])
def test_note_format(rules_by_id, body, bad):
    assert bool(flagged(rules_by_id["note-format"], body)) is bad


def test_note_count(rules_by_id):
    note = "<p><strong><em>Note:</em></strong><em> x.</em></p>"
    assert not flagged(rules_by_id["note-count"], note * 2)
    assert flagged(rules_by_id["note-count"], note * 3)


# ---------------------------------------------------------------- keywords + notes field

@pytest.mark.parametrize("keywords,count", [
    ("PaperCut, printing, swipe_to_print", 0),
    ("", 1),
    ("swipe to print, printing", 1),
    ("printing printer papercut", 1),
])
def test_keywords(rules_by_id, keywords, count):
    assert len(flagged(rules_by_id["keywords"], "<p>x</p>", keywords=keywords)) == count


def test_keywords_skipped_when_source_has_none(rules_by_id):
    assert flagged(rules_by_id["keywords"], "<p>x</p>", keywords=None) == []


def test_notes_urls(rules_by_id):
    body = '<a href="https://a.edu/x">A</a> <a href="https://b.edu/">B</a> <a href="#top">top</a>'
    findings = flagged(rules_by_id["notes-field-urls"], body, notes="See https://a.edu/x")
    assert [f.snippet for f in findings] == ["https://b.edu/"]
    assert flagged(rules_by_id["notes-field-urls"], body, notes=None) == []


# ---------------------------------------------------------------- performance

def test_lists_and_structure_handle_long_nbsp_runs_quickly(rules_by_id):
    """Pasted Word content can end a list item with hundreds of non-breaking spaces.
    A regex with overlapping alternatives once took minutes on one real article."""
    import time

    junk = "<span data-ccp-props='{}'>" + "\xa0 " * 400 + "</span>"
    body = ("<p>Intro.</p><hr>" + "<p>&nbsp;</p>" * 200
            + f"<h2>Steps</h2><ol><li><strong>Open</strong> it.{junk}</li><li><strong>Go</strong>.</li></ol>"
            + f"<ul><li><ul><li>Item{junk}</li></ul></li><li>Two.{junk}</li></ul>")
    start = time.perf_counter()
    flagged(rules_by_id["lists"], body)
    flagged(rules_by_id["structure"], body)
    assert time.perf_counter() - start < 2


# ---------------------------------------------------------------- false positives found on real articles

@pytest.mark.parametrize("text", [
    "When am I required to submit a form?",
    "How will I access ConneX?",
    "What do I need to know about livecasting?",
])
def test_first_person_allows_reader_questions_anywhere(rules_by_id, text):
    assert flagged(rules_by_id["first-person"], f"<p>{text}</p>") == []


def test_first_person_still_flags_statements_near_questions(rules_by_id):
    assert flagged(rules_by_id["first-person"], "<p>Questions? Contact us.</p>")
    assert flagged(rules_by_id["first-person"], "<p>I can help. Any questions?</p>")


def test_neu_allowed_in_addresses(rules_by_id):
    body = "<p>Print to print.nunet.neu.edu or visit http://www.ats.neu.edu/x.</p>"
    assert flagged(rules_by_id["glossary-terms"], body) == []


def test_anchor_with_encoded_spaces(rules_by_id):
    body = '<p><a name="Back to top"></a>Intro</p><a href="#Back%20to%20top">Back to top</a>'
    assert flagged(rules_by_id["anchor-links"], body) == []


def test_keywords_without_commas(rules_by_id):
    [f] = flagged(rules_by_id["keywords"], "<p>x</p>", keywords="print perf review")
    assert "Separate keywords with commas" in f.message


# ---------------------------------------------------------------- decisions of 2026-12-21

@pytest.mark.parametrize("title,ok", [
    ("How can I get my transcript?", True),      # any question title passes
    ("Why do I have a hold?", True),
    ("FAQ: Equipment Checkout", True),
    ("Individual Instruction Registration", False),
    ("How to: Archive old emails", False),
])
def test_title_accepts_any_question(rules_by_id, title, ok):
    assert (flagged(rules_by_id["title-format"], "<p>x</p>", title=title) == []) is ok


@pytest.mark.parametrize("text,bad", [
    ("Log in with your Northeastern credentials.", True),
    ("Northeastern University offers this. Northeastern also offers that.", False),
])
def test_northeastern_university_first(rules_by_id, text, bad):
    findings = [f for f in flagged(rules_by_id["first-reference"], f"<p>{text}</p>") if "Northeastern" in f.message]
    assert bool(findings) is bad


@pytest.mark.parametrize("text,bad", [
    ("Open to the NU community.", True),
    ("Control the flow of NU data.", True),
    ("Officers on NU Engage get access.", False),   # name
    ("Read the NU Core requirements.", False),
    ("Bring your NUID.", False),
])
def test_nu_abbreviation(rules_by_id, text, bad):
    assert bool(flagged(rules_by_id["nu-abbreviation"], f"<p>{text}</p>")) is bad


@pytest.mark.parametrize("text,bad", [
    ("After June 30, Students will be required to register.", False),  # after a number, like a sentence start
    ("All current Students must register.", True),
    ("Email the Faculty about it.", True),
    ("Access to the Banner Student system is granted.", False),  # product name
    ("Open the Student Hub.", False),
    ("Students must register.", False),                          # sentence start
])
def test_constituent_lowercase(rules_by_id, text, bad):
    assert bool(flagged(rules_by_id["constituent-lowercase"], f"<p>{text}</p>")) is bad


def test_manual_checklist_loads():
    from kbaudit import engine

    items = engine.load_manual_checks()
    assert {"tone-and-voice", "title-matches-body", "intro-describes-topic"} <= {i["id"] for i in items}
    assert all(i["text"] and i["guide"] for i in items)
