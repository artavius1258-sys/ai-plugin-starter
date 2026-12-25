import unittest

from ai_plugin_starter import BUILTIN_TOOLS, Registry, ToolError


class BuiltinTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()
        for t in BUILTIN_TOOLS:
            self.registry.register(t)

    def test_text_stats(self):
        result = self.registry.dispatch(
            "text_stats", {"text": "hello world\nsecond line"}
        )
        self.assertEqual(result, {"characters": 23, "words": 4, "lines": 2})

    def test_text_stats_empty(self):
        self.assertEqual(
            self.registry.dispatch("text_stats", {"text": ""}),
            {"characters": 0, "words": 0, "lines": 1},
        )

    def test_slugify(self):
        self.assertEqual(
            self.registry.dispatch("slugify", {"text": "Hello, World! 2026"}),
            {"slug": "hello-world-2026"},
        )

    def test_slugify_empty_raises(self):
        with self.assertRaises(ToolError):
            self.registry.dispatch("slugify", {"text": "!!!"})


if __name__ == "__main__":
    unittest.main()
