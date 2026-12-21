# Style guide coverage

How each guideline in `docs/style_guide.md` is checked. Rule ids are in `rules/style_rules.yaml`.

- **Automatic**: a rule checks it.
- **Partial**: a rule catches the common mistakes, but a person still has to judge the rest.
- **Manual**: a script can't judge it reliably. These are in the `manual_checks` list in
  `rules/style_rules.yaml`, which the HTML report shows as an editor checklist.

## 2. Voice and tone

| Guideline | Coverage | Rule |
|---|---|---|
| No first person (I, we, us, our) | Automatic | `first-person` |
| Address the reader as "you" in the instructions | Manual | checklist `tone-and-voice` |
| Neutral third person allowed in a broad intro | Manual | checklist `tone-and-voice` |
| Friendly, informal tone | Manual | checklist `tone-and-voice` |

## 3. Article types

| Guideline | Coverage | Rule |
|---|---|---|
| Title is a question or "FAQ: Topic" (any question title passes, decided 2026-12-21) | Automatic | `title-format` |
| Title is in the reader's own words ("customer speak") | Manual | checklist `title-in-readers-words` |
| Title type matches the body (how-to is step-by-step, explanation is descriptive) | Manual | checklist `title-matches-body` |

## 4. Article structure

| Guideline | Coverage | Rule |
|---|---|---|
| Open with an intro paragraph | Partial: checks that the article starts with a paragraph; whether it describes the topic is on the checklist | `structure`, checklist `intro-describes-topic` |
| Horizontal line after the intro | Automatic | `structure` |
| Horizontal line before each section | Automatic | `structure` |
| Heading 2 for sections, Heading 3 for sub-sections | Automatic | `headings` |
| Headings in sentence case | Partial: proper nouns must be in the `proper_nouns` list | `headings` |
| Headings imperative, no "-ing" | Partial: catches "-ing" openers; present tense isn't checked | `headings` |
| Table of contents for longer articles | Automatic: 3 or more Heading 2 sections | `long-article` |
| "Back to top" link at the end of each section | Automatic: 3 or more Heading 2 sections | `long-article` |
| "Back to top" links stay on the page | Automatic | `anchor-links` |
| Requirements listed after the intro, linking to setup articles | Manual | checklist `requirements` |
| Every URL listed in the Notes field | Automatic, once the API source reads the field (`description`) | `notes-field-urls` |
| Keywords: comma-separated, multi-word joined with underscores | Automatic (field `meta`) | `keywords` |
| Keywords are words a reader would actually search for | Manual | checklist `keywords-useful` |

## 5. Formatting

| Guideline | Coverage | Rule |
|---|---|---|
| Numbered list for steps | Partial: catches steps typed as "Step 1" or "1." | `typed-step-numbers` |
| Bold the action verb in each step | Automatic | `lists` |
| Blank line between numbered steps | Automatic | `lists` |
| Bullets end with a period | Automatic | `lists` |
| Bullets single-spaced | Automatic | `lists` |
| Bulleted list only for non-sequential items | Manual | checklist `right-kind-of-list` |
| UI text of two or more words in single quotes | Partial: catches double quotes after select, choose, click and similar verbs | `ui-text-quotes`, checklist `ui-text-quoted` |
| `>` for menu and file paths | Partial: catches arrows like `->`, `→`, `»` | `menu-paths` |
| Descriptive link text (no "click here", bare URL or file name) | Automatic | `link-text` |
| Other articles and sites open in a new window; same-page links don't | Automatic | `link-target` |
| Relative URLs for KB articles and catalog pages | Automatic | `link-target` |
| Tables only for true tabular data | Manual | checklist `tables-for-data` |
| Table caption and scoped header cells | Automatic | `table-accessibility` |
| Table at most 700px wide | Automatic | `table-width` |
| Table border, padding and row hover style | Not checked (set by the table template) | |
| Images purposeful, not crowding the article | Manual | checklist `images-purposeful` |
| Image widths 150, 250, 500 or 700px | Automatic | `image-format` |
| Image 1px border | Automatic | `image-format` |
| Image alt text | Automatic | `image-alt-text` |
| Images in line, without extra indentation | Manual | checklist `images-purposeful` |

## 6. Style details

| Guideline | Coverage | Rule |
|---|---|---|
| Drop ":00" on the hour | Automatic | `time-on-the-hour` |
| "a.m."/"p.m." lowercase with periods and a space | Automatic | `time-am-pm` |
| Colon, not period, in times | Automatic | `time-separator` |
| Time zone uppercase ("ET") | Automatic | `time-zone` |
| Acronyms spelled out on first use | Partial: known acronyms and proper nouns are skipped through lists | `acronyms` |
| Phone numbers with periods | Automatic | `phone-format` |
| "Note:" bold italic, sentence italic | Automatic | `note-format` |
| Notes used sparingly | Automatic (more than 2) | `note-count` |

## 7. Key IT terms

| Term | Coverage | Rule |
|---|---|---|
| Cellphone, cyber-, drop-down, email, eduroam, internet, Microsoft 365, NUwave, Q: drive, website | Automatic | `glossary-terms` |
| MFA, not Duo or "multifactor authentication" | Automatic ("Duo Mobile" and "multifactor authentication (MFA)" allowed) | `glossary-terms` |
| IT Service Desk, not Help Desk | Automatic | `glossary-terms` |
| login (noun) vs. log in (verb) | Partial: catches "login to" and "you login" | `glossary-terms` |
| setup (noun) vs. set up (verb) | Partial: catches common patterns | `glossary-terms` |
| Term, not semester | Automatic ("Semester In" allowed) | `glossary-terms` |
| NEU / neu never used | Automatic | `glossary-terms` |
| Select or choose, not click | Automatic (info only, since "click" is allowed) | `click-select` |
| IT Services before ITS; Microsoft Teams before Teams | Automatic | `first-reference` |
| IT Service Desk: offer phone, email and chat | Manual | checklist `service-desk-contact` |
| "Northeastern University" first in external content | Automatic: all KB content counts as external (decided 2026-12-21) | `first-reference` |
| NU only for informal internal use | Automatic: flagged in all articles; names like "NU Engage" are skipped | `nu-abbreviation` |
| Constituent types lowercase (student, instructor, staff) | Partial (info): flagged after a lowercase word, skipping names like "Student Hub" | `constituent-lowercase` |
| "Northeastern username" for Shibboleth SSO | Manual | checklist `shibboleth-username` |
| AP Stylebook in general | Manual | checklist `ap-style` |

## Decisions

Made by the Knowledge Base Manager on 2026-12-21, when the rules were written.

1. **Judgment rules** (tone, second person, title in the reader's words, title matches the body,
   intro describes the topic, and the other "Manual" rows): shown as an editor checklist in the
   HTML report. No AI checks.
2. **"Longer articles"** for the table of contents and "Back to top" links: 3 or more Heading 2
   sections (`long-article` → `min_sections`).
3. **Audience:** all KB content is external. "Northeastern University" comes first, "NU" is
   flagged, and capitalized constituent types are reported as info.
4. **Titles:** any question title passes, as does "FAQ: Topic". Only titles that are neither are
   flagged.
