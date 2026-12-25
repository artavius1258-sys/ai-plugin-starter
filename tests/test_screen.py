import unittest
from unittest import mock

from ai_plugin_starter.screen import _grab, screenshot


class ScreenTests(unittest.TestCase):
    def test_tool_is_registered_with_optional_directory(self):
        schema = screenshot.schema()
        self.assertEqual(schema["name"], "screenshot")
        self.assertEqual(schema["parameters"]["required"], [])
        self.assertIn("directory", schema["parameters"]["properties"])

    def test_grab_writes_png_and_reports_size(self):
        class FakeImage:
            size = (1920, 1080)

            def save(self, target):
                with open(target, "wb") as fh:
                    fh.write(b"\x89PNG\r\n\x1a\n")

        class FakeGrab:
            @staticmethod
            def grab(all_screens=True):
                return FakeImage()

        fake_module = mock.Mock(ImageGrab=FakeGrab)
        with mock.patch.dict("sys.modules", {"PIL": mock.Mock(ImageGrab=FakeGrab),
                                             "PIL.ImageGrab": fake_module}):
            result = _grab(None)

        self.assertTrue(result["path"].endswith(".png"))
        self.assertEqual((result["width"], result["height"]), (1920, 1080))


if __name__ == "__main__":
    unittest.main()
