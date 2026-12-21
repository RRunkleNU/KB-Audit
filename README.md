# KB-Audit

Audit the style and editorial guideline compliance of the entire ServiceNow KB, or one at a time.
It checks articles against Northeastern's editorial style guide (`docs/style_guide.md`) and lists
each problem it finds per article.

**Status:** step 1 of the build. Reads local HTML files, runs 5 starter rules and writes a CSV.
The ServiceNow API source, portal crawler and HTML report come later (see `CLAUDE.md`).

## Setup (once)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Run

```powershell
kbaudit --source local --path samples --csv findings.csv
kbaudit --source local --path samples --kb "IT Services"
```

Without `--csv`, findings print to the screen.

## Rules

Rules live in `rules/style_rules.yaml`, not in the code. Each rule has an `id`, a plain-language
`description`, a `severity` (error, warning or info), a `type` and its `params`.

| Type | What it checks |
|---|---|
| `regex` | Text that must not appear (or must appear) in the title or body |
| `preferred_terms` | Wrong term → approved term from the glossary |
| `html_link_text` | Vague link text ("click here") and bare URLs |
| `html_img_alt` | Images with missing or file-name alt text |

## Local article files

One article per `.html` file. Metadata goes in `<head>`:

```html
<title>How do I reset my password?</title>
<meta name="number" content="KB0012345">
<meta name="kb_knowledge_base" content="IT Services">
```

## Tests

```powershell
pytest
```
