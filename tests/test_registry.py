import unittest

from ai_plugin_starter import Param, Registry, Tool, ToolError


def echo(text: str) -> dict:
    return {"text": text}


ECHO = Tool(
    name="echo",
    description="Echo text back.",
    fn=echo,
    params=(Param("text", str, "Text to echo."),),
)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()
        self.registry.register(ECHO)

    def test_register_and_names(self):
        self.assertEqual(self.registry.names(), ["echo"])
        self.assertIs(self.registry.get("echo"), ECHO)

    def test_duplicate_registration_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(ECHO)

    def test_dispatch_calls_tool(self):
        self.assertEqual(
            self.registry.dispatch("echo", {"text": "hi"}), {"text": "hi"}
        )

    def test_dispatch_unknown_tool(self):
        with self.assertRaises(ToolError):
            self.registry.dispatch("nope", {})

    def test_dispatch_bad_arguments(self):
        with self.assertRaises(ToolError):
            self.registry.dispatch("echo", {})

    def test_schemas_sorted_by_name(self):
        self.assertEqual([s["name"] for s in self.registry.schemas()], ["echo"])


if __name__ == "__main__":
    unittest.main()
