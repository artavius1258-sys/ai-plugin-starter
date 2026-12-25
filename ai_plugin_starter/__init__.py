"""ai-plugin-starter: a tiny toolkit for writing agent-callable tools."""

from .builtin import BUILTIN_TOOLS, slugify, text_stats
from .live_share import LiveShare, live_share
from .registry import Registry
from .screen import screenshot
from .tool import Param, Tool, ToolError, tool

__all__ = [
    "BUILTIN_TOOLS",
    "Param",
    "Registry",
    "Tool",
"ToolError",
"LiveShare",
"live_share",
"screenshot",
    "slugify",
    "text_stats",
    "tool",
]
