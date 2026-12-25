import unittest

from ai_plugin_starter import Param, Tool, ToolError


def add(a: int, b: int = 1) -> int:
    return a + b


ADD = Tool(
    name="add",
    description="Add two integers.",
    fn=add,
    params=(
        Param("a", int, "First addend."),
        Param("b", int, "Second addend.", required=False, default=1),
    ),
)


class ToolTests(unittest.TestCase):
    def test_schema_marks_required_and_defaults(self):
        schema = ADD.schema()
        self.assertEqual(schema["name"], "add")
        self.assertEqual(schema["parameters"]["required"], ["a"])
        self.assertEqual(
            schema["parameters"]["properties"]["b"]["default"], 1
        )
        self.assertFalse(schema["parameters"]["additionalProperties"])

    def test_validate_fills_defaults(self):
        self.assertEqual(ADD.validate({"a": 2}), {"a": 2, "b": 1})

    def test_missing_required_argument(self):
        with self.assertRaises(ToolError) as ctx:
            ADD.validate({})
        self.assertIn("missing required argument 'a'", str(ctx.exception))

    def test_unknown_argument(self):
        with self.assertRaises(ToolError):
            ADD.validate({"a": 1, "c": 3})

    def test_wrong_type(self):
        with self.assertRaises(ToolError):
            ADD.validate({"a": "2"})

    def test_bool_is_not_an_int(self):
        with self.assertRaises(ToolError):
            ADD.validate({"a": True})

    def test_call_runs_function(self):
        self.assertEqual(ADD(a=3, b=4), 7)


if __name__ == "__main__":
    unittest.main()
