# ai-plugin-starter

[![Tests](https://github.com/artavius1258-sys/ai-plugin-starter/actions/workflows/tests.yml/badge.svg)](https://github.com/artavius1258-sys/ai-plugin-starter/actions/workflows/tests.yml)

Starter repository for building useful AI plugins and integrations.

A small, dependency-free Python toolkit for writing AI plugin "tools" that are
safe to call from an agent: strict argument validation, structured results,
JSON-Schema export (so the same tool works with any LLM provider), and a
built-in test suite.

## Layout

```
ai_plugin_starter/
  __init__.py      public exports
  tool.py          Tool base class, ToolError, schema export
  registry.py      Registry: register, lookup, dispatch, schema list
  builtin.py       example tools (text stats, word count, slugify)
tests/
  test_tool.py     unit tests
  test_registry.py
  test_builtin.py
main.py            runnable demo: dispatch a couple of calls
```

## Quick start

```bash
python main.py
python -m unittest discover -s tests -v
```

```python
from ai_plugin_starter import Registry, tool

registry = Registry()

@tool(name="greet", description="Greet someone by name")
def greet(name: str) -> dict:
    return {"message": f"Hello, {name}!"}

registry.register(greet)
print(registry.dispatch("greet", {"name": "Ada"}))
print(registry.schemas())
```

## Adding a tool

Subclass `Tool` (or use the `@tool` decorator) and declare typed parameters.
`Registry.dispatch` validates arguments against the declared schema and raises
`ToolError` with a readable message on bad input, so an agent can recover
instead of crashing.

## Tests

```bash
python -m unittest discover -s tests -v
```
