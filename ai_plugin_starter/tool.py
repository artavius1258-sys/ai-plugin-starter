"""Core tool abstraction: validation, schema export and structured results."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional, Tuple

# Python type -> JSON Schema type. Kept deliberately small: extend as needed.
_JSON_TYPES: Dict[Any, str] = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
    list: "array",
    dict: "object",
}


class ToolError(Exception):
    """Raised when a tool is called with invalid arguments."""


@dataclass
class Param:
    """One declared tool parameter."""

    name: str
    type: Any = str
    description: str = ""
    required: bool = True
    default: Any = None

    def json_schema(self) -> Dict[str, Any]:
        schema: Dict[str, Any] = {
            "type": _JSON_TYPES.get(self.type, "string"),
            "description": self.description,
        }
        if not self.required:
            schema["default"] = self.default
        return schema


@dataclass
class Tool:
    """A callable an agent can invoke by name.

    ``fn`` receives keyword arguments only; ``params`` describes them and is
    used both to validate calls and to build the JSON Schema an LLM provider
    expects.
    """

    name: str
    description: str
    fn: Callable[..., Any]
    params: Tuple[Param, ...] = field(default_factory=tuple)

    def schema(self) -> Dict[str, Any]:
        properties = {p.name: p.json_schema() for p in self.params}
        required = [p.name for p in self.params if p.required]
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        }

    def validate(self, arguments: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Return a clean kwargs dict or raise ToolError."""
        arguments = {} if arguments is None else dict(arguments)
        known = {p.name for p in self.params}
        unknown = sorted(set(arguments) - known)
        if unknown:
            raise ToolError(
                f"{self.name}: unknown argument(s): {', '.join(unknown)}"
            )

        cleaned: Dict[str, Any] = {}
        for param in self.params:
            if param.name in arguments:
                value = arguments[param.name]
                if not _matches(value, param.type):
                    raise ToolError(
                        f"{self.name}: argument '{param.name}' expects "
                        f"{_JSON_TYPES.get(param.type, str)}, got "
                        f"{type(value).__name__}"
                    )
                cleaned[param.name] = value
            elif param.required:
                raise ToolError(f"{self.name}: missing required argument '{param.name}'")
            else:
                cleaned[param.name] = param.default
        return cleaned

    def __call__(self, **kwargs: Any) -> Any:
        return self.fn(**self.validate(kwargs))


def _matches(value: Any, expected: Any) -> bool:
    """Type check that keeps bool from passing as int (bool is an int in Python)."""
    if expected is bool:
        return isinstance(value, bool)
    if expected is int:
        return isinstance(value, int) and not isinstance(value, bool)
    if expected is float:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, expected)


def tool(
    name: str,
    description: str = "",
    params: Optional[Tuple[Param, ...]] = None,
) -> Callable[[Callable[..., Any]], Tool]:
    """Decorator that wraps a function as a Tool."""

    def decorator(fn: Callable[..., Any]) -> Tool:
        return Tool(
            name=name,
            description=description or (fn.__doc__ or "").strip(),
            fn=fn,
            params=params or (),
        )

    return decorator
