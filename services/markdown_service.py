"""Markdown -> HTML conversion tuned for Watson Orchestrate reports.

Watson sometimes returns:
- markdown tables
- bold/italic emphasis
- emoji-prefixed headers
- ASCII separators like ---

We use python-markdown with `tables`, `fenced_code` and `sane_lists` to
get clean, semantic HTML that fits nicely inside the report card.
"""
from __future__ import annotations

import markdown

_MD_EXTENSIONS = [
    "tables",
    "fenced_code",
    "sane_lists",
    "nl2br",
]


def markdown_to_html(text: str) -> str:
    if not text:
        return ""
    html = markdown.markdown(text, extensions=_MD_EXTENSIONS)
    return html

# Made with Bob
