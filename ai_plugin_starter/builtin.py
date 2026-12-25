"""Example tools shipped with the starter."""

from __future__ import annotations

import re
from typing import Any, Dict

from .tool import Param, Tool, ToolError

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _text_stats(text: str) -> Dict[str, Any]:
    """Count characters, words and lines in a piece of text."""
    lines = text.splitlines() or [""]
    words = text.split()
    return {
        "characters": len(text),
        "words": len(words),
        "lines": len(lines),
    }


def _slugify(text: str) -> Dict[str, Any]:
    """Turn a title into a URL-friendly slug."""
    slug = _SLUG_RE.sub("-", text.lower()).strip("-")
    if not slug:
        raise ToolError("slugify: text produced an empty slug")
    return {"slug": slug}


text_stats = Tool(
    name="text_stats",
    description="Count characters, words and lines in text.",
    fn=_text_stats,
    params=(Param("text", str, "The text to measure."),),
)

slugify = Tool(
    name="slugify",
    description="Convert a title into a URL-friendly slug.",
    fn=_slugify,
    params=(Param("text", str, "The text to slugify."),),
)

BUILTIN_TOOLS = (text_stats, slugify)
