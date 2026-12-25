import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from ai_plugin_starter import Registry, SCREEN_CONTROL_TOOLS  # noqa: E402
import hotkey_runner  # noqa: E402

try:
    import PIL  # noqa: F401
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False
import screenshot_watch  # noqa: E402
import watch_fill  # noqa: E402


class FakeRegistry(Registry):
    def __init__(self):
        super().__init__()
        self.calls = []

    def dispatch(self, name, arguments=None):
        self.calls.append((name, arguments or {}))
        return {"ok": True}


class ScriptTests(unittest.TestCase):
    def test_hotkey_runner_runs_steps_in_order(self):
        reg = FakeRegistry()
        steps = [
            {"do": "click", "x": 1, "y": 2},
            {"do": "wait", "seconds": 0},
            {"do": "type", "text": "hi"},
            {"do": "press", "keys": "enter"},
        ]
        done = hotkey_runner.run_steps(reg, steps, sleep=lambda s: None)
        self.assertEqual(done, [0, 1, 2, 3])
        names = [c[0] for c in reg.calls]
        self.assertEqual(names, ["mouse_click", "type_text", "press_keys"])

    def test_hotkey_runner_rejects_unknown_step(self):
        with self.assertRaises(RuntimeError) as ctx:
            hotkey_runner.run_steps(FakeRegistry(), [{"do": "explode"}], sleep=lambda s: None)
        self.assertIn("step 0", str(ctx.exception))

    def test_watch_fill_skips_fields_without_coords(self):
        reg = FakeRegistry()
        summary = watch_fill.run_plan(reg, {
            "fields": [{"value": "no coords"}, {"x": 10, "y": 20, "value": "hi"}],
            "gap": 0,
        }, sleep=lambda s: None)
        self.assertEqual(len(summary["skipped"]), 1)
        self.assertEqual(len(summary["filled"]), 1)
        self.assertFalse(summary["submitted"])
        names = [c[0] for c in reg.calls]
        self.assertIn("mouse_click", names)
        self.assertIn("type_text", names)

    def test_watch_fill_clears_by_default(self):
        reg = FakeRegistry()
        watch_fill.run_plan(reg, {"fields": [{"x": 1, "y": 2, "value": "v"}], "gap": 0},
                            sleep=lambda s: None)
        presses = [c[1]["keys"] for c in reg.calls if c[0] == "press_keys"]
        self.assertEqual(presses, ["ctrl+a", "delete"])

    def test_watch_fill_clicks_submit(self):
        reg = FakeRegistry()
        summary = watch_fill.run_plan(reg, {"fields": [], "submit": {"x": 5, "y": 6}},
                                      sleep=lambda s: None)
        self.assertTrue(summary["submitted"])

    @unittest.skipUnless(HAVE_PIL, "Pillow is not installed")
    def test_diff_percent_identical_is_zero(self):
        from PIL import Image

        a = Image.new("RGB", (10, 10), (1, 2, 3))
        b = Image.new("RGB", (10, 10), (1, 2, 3))
        self.assertEqual(screenshot_watch.diff_percent(a, b), 0.0)

    @unittest.skipUnless(HAVE_PIL, "Pillow is not installed")
    def test_diff_percent_all_different_is_100(self):
        from PIL import Image

        a = Image.new("RGB", (10, 10), (1, 2, 3))
        b = Image.new("RGB", (10, 10), (9, 9, 9))
        self.assertEqual(screenshot_watch.diff_percent(a, b), 100.0)

    @unittest.skipUnless(HAVE_PIL, "Pillow is not installed")
    def test_diff_percent_partial(self):
        from PIL import Image

        a = Image.new("RGB", (10, 10), (0, 0, 0))
        b = Image.new("RGB", (10, 10), (0, 0, 0))
        b.putpixel((0, 0), (255, 255, 255))
        self.assertAlmostEqual(screenshot_watch.diff_percent(a, b), 1.0)


if __name__ == "__main__":
    unittest.main()
