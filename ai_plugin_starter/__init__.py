"""ai-plugin-starter: a tiny toolkit for writing agent-callable tools."""

from .builtin import BUILTIN_TOOLS, slugify, text_stats
from .registry import Registry
from .screen import screenshot
from .tool import Param, Tool, ToolError, tool

__all__ = [
    "BUILTIN_TOOLS",
    "Param",
    "Registry",
    "Tool",
    "ToolError",
    "screenshot",
    "slugify",
    "text_stats",
    "tool",
]
