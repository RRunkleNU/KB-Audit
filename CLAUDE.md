# KB Style Auditor — Project Brief

## What this is
A tool that audits ServiceNow knowledge base articles at Northeastern for compliance
with our style and editorial guidelines. It can audit an entire knowledge base or
a single selected KB, and it produces a report of violations per article.

Owner: [your name], Knowledge Base Manager
Instance: [https://<instance>.service-now.com]
Service Portal base: [https://<portal-url>]

## Architecture (keep these layers separate)
1. **Sources** (pluggable; same output shape: list of Article objects)
   - `api_source`: ServiceNow Table API, `kb_knowledge` table, filtered by
     `kb_knowledge_base` sys_id. Read-only. Pull: number, short_description,
     text (HTML), kb_knowledge_base, kb_category, workflow_state, sys_updated_on,
     author, sys_id.
   - `portal_source`: fallback when no API credentials. Crawls public Service
     Portal article pages with Playwright (pages are JS-rendered). Published
     public articles only.
   - `local_source`: reads HTML files from `samples/` for testing.
2. **Rules engine**: rules defined in `rules/style_rules.yaml`, NOT hardcoded.
   Rule types: regex/banned phrases, preferred terms (wrong -> right),
   length limits (title, paragraphs), required sections/headings,
   HTML checks (alt text, heading order, link text like "click here").
   Each rule has: id, description, severity (error/warning/info), type, params.
   Optional later: AI-assisted checks for judgment rules (tone, clarity),
   clearly marked as such in reports.
3. **Reporters**: HTML report (filterable by KB, severity, rule) and CSV export.
   Each finding: article number, title, KB, rule id, severity, snippet, link to
   the article.
4. **CLI**: `kbaudit --source api|portal|local --kb "<KB name or sys_id>"`
   (omit --kb to audit all KBs), `--out report.html`, `--csv findings.csv`.

## Tech choices
- Python 3.11+, packaged so it can be downloaded and run with one install step.
- requests (API), Playwright (portal), BeautifulSoup (HTML parsing),
  PyYAML, Jinja2 (HTML report), pytest.
- Credentials from environment variables or a `.env` file (never committed):
  SN_INSTANCE, SN_USER, SN_PASSWORD (or OAuth client id/secret).
- Handle API pagination (sysparm_limit / sysparm_offset) and rate limits.
- Strictly read-only against ServiceNow. Never write to the instance.

## Reference material in this repo
- `docs/style_guide.[md|pdf|docx]`: the source of truth for rules.
- `samples/`: example articles, including known violations, for tests.

## Build order
1. Article data model + `local_source` + 3–5 rules + CSV output, with tests
   against `samples/`.
2. Translate the full style guide into `rules/style_rules.yaml`; flag any rule
   that can't be checked automatically and ask me how to handle it.
3. HTML report.
4. `api_source` (once credentials exist).
5. `portal_source` fallback.
6. Packaging + README for colleagues.
7. Later phases (discuss first): browser extension for in-editor checks and/or
   a ServiceNow scoped app, both reusing `style_rules.yaml`.

## Working agreements
- Ask before adding dependencies or changing the architecture above.
- Write tests for each rule type.
- Keep rule wording in reports plain enough for article authors.
