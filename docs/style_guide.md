# Northeastern University — Editorial Guidelines for the IT Knowledge Base

This is the full source of truth for editing and drafting ServiceNow IT knowledge base (KB) articles.
It is built on The Associated Press Stylebook, Northeastern's designated style authority for marketing
and communications writing, supplemented by Webster's New World College Dictionary for anything AP
doesn't cover. For broader brand voice and external-facing copy, see Northeastern University External
Affairs' guide at brand.northeastern.edu/guide/editorial/style/.

## 1. Style Foundation

- Primary reference: **The Associated Press Stylebook**.
- Secondary reference for anything AP doesn't cover: **Webster's New World College Dictionary**.

## 2. Voice and Tone

KB articles should feel friendly and personal.

- Write in an informal tone and address the reader directly using the second-person pronoun "you"
  throughout the instructional body of the article.
- If an article opens with an intro meant for a broad or mixed audience, it's acceptable to drop "you"
  in that intro section and use a more neutral, third-person voice before switching to "you" in the
  instructions.
  - Informal: "There are two ways that you can set up an email account in the Mail app on your iOS
    device."
  - Neutral: "There are two ways that users can set up an email account in the Mail app on an iOS
    device."
- **Never use first-person pronouns — I, we, us, our.** Keep the focus on the reader and the service
  or solution being described, not on the department writing the article.

## 3. Knowledge Article Types

Every KB article falls into one of three types. Phrase the short description (article title)
according to its type.

### How do I…? articles
The bulk of the knowledge base. Phrase these in customer speak — the way a user would actually ask the
question — and write the body as instructive, step-by-step text.
- How do I claim my student account?
- How do I print to a Northeastern general-use printer?
- How do I access SPSS Statistics software?

### FAQ articles
Cover frequently asked questions on a popular topic; informational rather than task-based.
- FAQ: VPN and Remote Access
- FAQ: Equipment Checkout
- FAQ: Email and Calendar

### Explanations of services or applications
Cover a Northeastern system, service, or piece of technology; written with descriptive, not
instructive, text.
- What Northeastern services and systems can I use as a Northeastern alumnus?
- What technology is available in individual Northeastern University classrooms?
- What is NUwave?

## 4. Article Structure

- **Intro and body**: Open with a general description of the topic (e.g., an MFA article should open
  by briefly explaining what MFA is). Insert a horizontal line (`<hr/>`) after the intro, before the
  solution or explanation begins.
- **Sections and horizontal lines**: Use a horizontal line to separate:
  - The introduction and the solution or explanation.
  - The introduction and the table of contents.
  - The table of contents and the solution or explanation.
  - Distinct, independently-readable sections within the solution.
  - For longer articles with multiple sections, close each section with a "Back to top" link followed
    by a line break.
- **Headings**: Start each new section with Heading 2, sub-sections with Heading 3. Everything else is
  paragraph text, a list, or a table. Sentence case, present tense, imperative voice, no "-ing" suffix.
  - Correct: "Add account to Outlook for Mac."
  - Incorrect: "Adding Account to Outlook for Mac."
- **Table of contents**: Include for longer articles or ones with multiple solution steps. Generated
  from Heading 2/3 text — edit section titles first, then refresh the table of contents.
- **Requirements (optional)**: If there are prerequisites, list them directly after the intro,
  followed by a line break, and link to the articles that cover setup.
- **Notes field**: List every URL used in the article in the Notes field so broken links are easy to
  audit. Also used for comments between writers about future updates.
- **Keywords**: Comma-separated, single-word keywords a reader would actually search for. Multi-word
  phrases are joined with an underscore.
  - Example (from "How do I print to the PaperCut printers via email?"): PaperCut, printing, software,
    printer, print, Husky, mail, email, swipe_to_print, PaperCut_printers.

## 5. Formatting Standards

- **Lists**: Numbered list for instructional steps; bold the action verb in each step. Separate steps
  with a full blank line. Bulleted list only for non-sequential items; end every bulleted item with a
  period, even single words or short phrases.
- **Bullet spacing** (team rule added 2026-11-19): bulleted items are single-spaced, one line each,
  with no blank line between bullets. In ServiceNow HTML this means no trailing `<br>`, `<br><br>` or
  `&nbsp;` before `</li>` in a `<ul>`, and no `<p>` wrapped around a bullet's text. This does not
  change numbered steps, which keep a full blank line between steps.
- **UI text**: Any interface text of two words or more is set in single quotation marks. E.g., "select
  'Search for Duplicates'."
- **Menu and file paths**: Use the right angle bracket (`>`) for a sequence of menu selections or a
  file path. E.g., "Mail > Add Account"; "Macintosh HD > Users > Home Folder > Library > Application
  Support."
- **Links**: Link text is always a descriptive phrase, never a bare URL or file name. Links to other
  KB/external articles open in 'New Window (_blank)'; same-page anchor links use 'None (Use
  Implicit)'. Relative URLs (built from a 32-character sys_id) are used only for other KB articles,
  tech service catalog pages, or service request pages; use absolute URLs for anything outside the
  portal.
- **Tables**: Reserve for true tabular data (tables are not very accessible). Every table needs a
  caption and properly scoped header cells (row or column). Standard style: 1px solid black border,
  4.5pt/0.25in cell padding, light-blue row hover, 700px max width.
- **Images**: Purposeful use only — enough to orient the reader, not so many they crowd the article.
  Approved widths: 150px, 250px, 500px, 700px. Always include alt text and a 1px border. Images sit in
  line with surrounding text or list items, without extra indentation.

## 6. Style Details

- **Time**: Drop `:00` for times on the hour; space before a.m./p.m. Keep the colon for times not on
  the hour.
  - Correct: "The lecture starts at 9 a.m." / "The lecture starts at 9:45 a.m."
  - Incorrect: "The lecture starts at 9:00 am." / "The lecture starts at 9.45 am."
  - Time zones spelled out in full, uppercase, when needed: "9 a.m. ET."
- **Acronyms**: Introduce every acronym in full context on first use, acronym in parentheses. E.g.,
  "the College of Engineering (COE)."
- **Phone numbers**: Periods between digit groups, never dashes or spaces: 617.373.4357.
- **Note format**: Bold italic "Note:" followed by an italicized sentence. Use sparingly — if an
  article needs more than one or two notes, consider restructuring instead.
- **Headings**: Sentence case, present tense, imperative voice, no "-ing" (repeated from Section 4 —
  it's easy to miss).

## 7. Key IT Terms (A–Z)

| Term | Usage |
|---|---|
| Cellphone | One word, no space. |
| Click | Acceptable, but "select" or "choose" is preferred (platform-agnostic). |
| Constituent types | Lowercase: student, instructor, staff. |
| Cyber- | No hyphen: cyberattack, cybersecurity, cyberterrorism. |
| Drop-down | Hyphenated as an adjective ("drop-down menu"). Never "dropdown." |
| Duo / MFA | Use MFA — not Duo or "multifactor authentication." |
| eduroam | Always lowercase, even at the start of a sentence. |
| Email | No hyphen (never "e-mail"). |
| First-person pronouns | Avoid I, we, us, our — keep focus on the audience and the service. |
| Internet | Always lowercase. |
| IT Service Desk | Not "Help Desk." Use "IT," not "ITS," and offer phone, email, and chat when possible. |
| IT Services (ITS) | Spell out "Services" on first reference; "ITS" is fine after that. |
| login vs. log in | Login is a noun ("your Northeastern login"); log in is a verb ("Log in to the Student Hub"). |
| Microsoft 365 | Correct term — not O365, Office 365, or Office365. |
| Microsoft Teams | Spell out on first reference; "Teams" is fine after, if unambiguous. |
| NEU / neu | Never use. Use Northeastern or Northeastern University externally; NU only internally. |
| Northeastern vs. Northeastern University | External: "Northeastern University" first, "Northeastern" after. Internal: "Northeastern" is fine first. |
| NU | Reserve for social icons, student groups, and informal internal correspondence. |
| NUwave | Not "NUWave." |
| Q: drive | Capital Q, colon, one space, lowercase d. |
| Setup vs. set up | Setup is a noun ("the software setup"); set up is a verb ("set up this computer"). |
| Term / semester | Use "term" in general communications, not "semester." |
| Username | For Shibboleth SSO, use "Northeastern username." |
| Website | One word, lowercase. |
