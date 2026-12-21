# KB-Audit

Audit the style and editorial guideline compliance of the entire ServiceNow KB, or one at a time.
It checks articles against Northeastern's editorial style guide (`docs/style_guide.md`) and lists
each problem it finds per article.

**Status:** steps 1–3 of the build. Reads local HTML files, checks them against 31 rules that
cover the whole style guide, and writes an HTML report and a CSV. The ServiceNow API source and
portal crawler come later (see `CLAUDE.md`).

## Setup (once)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Run

```powershell
kbaudit --source local --path samples --out report.html --csv findings.csv
kbaudit --source local --path samples --kb "IT Services" --out report.html
```

Without `--out` or `--csv`, findings print to the screen.

## The HTML report

`--out` writes one self-contained HTML file. Open it in any browser, or share it as a file; it
needs no server or internet connection.

- **Totals** for articles audited, articles with findings, and errors, warnings and info.
- **Filters** for knowledge base, severity, rule, and article number or title, with sorting.
- **Findings by rule:** how often each rule fires; select a row to filter by that rule.
- **One entry per article** with each problem, where it was found, and a link to the article.
- **Editor checklist** in each article for the guidelines a script can't judge (tone, whether
  the title matches the body, and so on). Ticks are saved in the browser that ticked them.
- **Download CSV** saves the findings that match the current filters.

A report of about 4,000 articles and 100,000 findings is about 9 MB and opens in about a second.

## Rules

Rules live in `rules/style_rules.yaml`, not in the code. Each rule has an `id`, a plain-language
`description`, a `severity` (error, warning or info), a `type`, the style guide section it comes
from (`guide`) and its `params`. To change wording, severity or word lists, edit the YAML; no
code changes are needed.

`docs/rule_coverage.md` lists every guideline in the style guide, the rule that checks it, and
the guidelines a script can't check (tone, for example) that still need an editor.

| Type | What it checks |
|---|---|
| `regex` | Text that must not appear (or must appear) in the title or body |
| `preferred_terms` | Wrong term → approved term from the glossary |
| `first_reference` | A short form (ITS) only after the full name (IT Services) |
| `acronyms` | Acronyms spelled out on first use |
| `headings` | Heading levels, sentence case, no "-ing" openers |
| `structure` | Intro first; horizontal lines after the intro and before sections |
| `long_article` | Table of contents and "Back to top" links in longer articles |
| `html_lists` | Bold verbs and spacing in steps; periods and spacing in bullets |
| `html_link_text`, `html_link_target`, `html_anchor_links` | Link wording, new-window targets, relative portal links, broken same-page links |
| `html_img_alt`, `html_img_format` | Alt text, approved widths, 1px border |
| `html_tables` | Caption, scoped header cells, width |
| `note_format`, `note_count` | "Note:" formatting, and not too many notes |
| `keywords`, `notes_urls` | Keywords field format; links listed in the Notes field |

### Reducing false positives

Most false positives come from proper nouns and known acronyms. Add them to the `proper_nouns`
or `known_acronyms` lists at the top of `rules/style_rules.yaml`.

## Local article files

One article per `.html` file. Metadata goes in `<head>`:

```html
<title>How do I reset my password?</title>
<meta name="number" content="KB0012345">
<meta name="kb_knowledge_base" content="IT Services">
<meta name="keywords" content="password, reset, Northeastern_login">
<meta name="notes" content="https://service.northeastern.edu/tech">
```

Leave out the `keywords` or `notes` tag to skip those checks for that file.

## Tests

```powershell
pytest
```
