"""ai-plugin-starter: a tiny toolkit for writing agent-callable tools."""

from .builtin import BUILTIN_TOOLS, slugify, text_stats
from .live_share import LiveShare, live_share
from .registry import Registry
from .screen import screenshot
from .screen_control import SCREEN_CONTROL_TOOLS
from .tool import Param, Tool, ToolError, tool

__all__ = [
    "BUILTIN_TOOLS",
    "SCREEN_CONTROL_TOOLS",
    "LiveShare",
    "Param",
    "Registry",
    "Tool",
    "ToolError",
    "live_share",
    "screenshot",
    "slugify",
    "text_stats",
    "tool",
]
