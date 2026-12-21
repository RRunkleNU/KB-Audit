"""Check functions, one per rule type. Each takes (Article, Rule) and yields Findings."""

from kbaudit.checks import html, structure, text

CHECKS = {
    # text
    "regex": text.check_regex,
    "preferred_terms": text.check_preferred_terms,
    "first_reference": text.check_first_reference,
    "acronyms": text.check_acronyms,
    # HTML
    "html_link_text": html.check_html_link_text,
    "html_link_target": html.check_html_link_target,
    "html_anchor_links": html.check_html_anchor_links,
    "html_img_alt": html.check_html_img_alt,
    "html_img_format": html.check_html_img_format,
    "html_tables": html.check_html_tables,
    "html_lists": html.check_html_lists,
    "note_format": html.check_note_format,
    "note_count": html.check_note_count,
    # structure and metadata
    "headings": structure.check_headings,
    "structure": structure.check_structure,
    "long_article": structure.check_long_article,
    "keywords": structure.check_keywords,
    "notes_urls": structure.check_notes_urls,
}
