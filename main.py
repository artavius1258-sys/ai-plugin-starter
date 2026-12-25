"""Demo: register the built-in tools and dispatch a couple of calls."""

from ai_plugin_starter import BUILTIN_TOOLS, Registry, ToolError


def main() -> None:
    registry = Registry()
    for t in BUILTIN_TOOLS:
        registry.register(t)

    print("tools:", ", ".join(registry.names()))
    print(registry.dispatch("text_stats", {"text": "hello world\nsecond line"}))
    print(registry.dispatch("slugify", {"text": "Hello, World! 2026"}))

    try:
        registry.dispatch("slugify", {})
    except ToolError as exc:
        print("expected error:", exc)


if __name__ == "__main__":
    main()
