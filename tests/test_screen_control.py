import unittest
from unittest import mock

from ai_plugin_starter import screen_control as sc


class FakeGui:
    FAILSAFE = True
    PAUSE = 0.02

    def __init__(self):
        self.calls = []

    def size(self):
        return (1920, 1080)

    def moveTo(self, x, y, duration=None):
        self.calls.append(("moveTo", x, y))

    def click(self, x, y, clicks=1, button="left", interval=None):
        self.calls.append(("click", x, y, button, clicks))

    def write(self, text, interval=None):
        self.calls.append(("write", text))

    def hotkey(self, *keys):
        self.calls.append(("hotkey",) + keys)

    def press(self, key):
        self.calls.append(("press", key))

    def scroll(self, amount):
        self.calls.append(("scroll", amount))


class ScreenControlTests(unittest.TestCase):
    def setUp(self):
        self.gui = FakeGui()
        patcher = mock.patch.object(sc, "_gui", return_value=self.gui)
        self.addCleanup(patcher.stop)
        patcher.start()

    def test_screen_size(self):
        self.assertEqual(sc._size(), {"width": 1920, "height": 1080})

    def test_move(self):
        self.assertEqual(sc._move(10, 20), {"action": "move", "x": 10, "y": 20})
        self.assertIn(("moveTo", 10, 20), self.gui.calls)

    def test_click_rejects_unknown_button(self):
        with self.assertRaises(sc.ToolError):
            sc._click(1, 2, button="thumb")

    def test_click_defaults(self):
        out = sc._click(5, 6)
        self.assertEqual(out["button"], "left")
        self.assertEqual(out["clicks"], 1)

    def test_type(self):
        out = sc._type("hello")
        self.assertEqual(out, {"action": "type", "characters": 5})
        self.assertIn(("write", "hello"), self.gui.calls)

    def test_press_chord(self):
        out = sc._press("ctrl+c")
        self.assertEqual(out["keys"], ["ctrl", "c"])
        self.assertIn(("hotkey", "ctrl", "c"), self.gui.calls)

    def test_press_single_key(self):
        sc._press("enter")
        self.assertIn(("press", "enter"), self.gui.calls)

    def test_press_empty_raises(self):
        with self.assertRaises(sc.ToolError):
            sc._press("   ")

    def test_scroll(self):
        out = sc._scroll(-3)
        self.assertEqual(out, {"action": "scroll", "amount": -3})

    def test_tools_are_declared(self):
        names = [t.name for t in sc.SCREEN_CONTROL_TOOLS]
        self.assertEqual(
            names,
            ["screen_size", "mouse_move", "mouse_click", "type_text", "press_keys", "scroll"],
        )


if __name__ == "__main__":
    unittest.main()
