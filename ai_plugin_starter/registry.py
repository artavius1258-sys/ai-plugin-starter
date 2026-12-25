"""Tool registry: registration, lookup, dispatch and schema export."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .tool import Tool, ToolError


class Registry:
    """Holds tools and dispatches calls to them by name."""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> Tool:
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool
        return tool

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def names(self) -> List[str]:
        return sorted(self._tools)

    def schemas(self) -> List[Dict[str, Any]]:
        """JSON Schemas for every tool, ready for an LLM provider's tool list."""
        return [self._tools[name].schema() for name in self.names()]

    def dispatch(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Any:
        """Call a tool by name, raising ToolError on unknown tool or bad args."""
        tool = self._tools.get(name)
        if tool is None:
            raise ToolError(f"unknown tool: {name}")
        return tool.fn(**tool.validate(arguments))
