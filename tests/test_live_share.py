import os
import tempfile
import time
import unittest

from ai_plugin_starter.live_share import LATEST, LiveShare, live_share


def fake_grab(target):
    with open(target, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
    return {"width": 800, "height": 600}


class LiveShareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_tool_schema(self):
        schema = live_share.schema()
        self.assertEqual(schema["name"], "live_share")
        self.assertEqual(schema["parameters"]["required"], [])
        self.assertIn("interval", schema["parameters"]["properties"])

    def test_capture_once_writes_latest(self):
        share = LiveShare(directory=self.tmp, grab=fake_grab)
        info = share.capture_once()
        self.assertTrue(os.path.exists(info["path"]))
        with open(os.path.join(self.tmp, LATEST)) as fh:
            self.assertEqual(fh.read().strip(), info["path"])
        self.assertEqual(info["count"], 1)

    def test_prune_keeps_max_shots(self):
        share = LiveShare(directory=self.tmp, max_shots=2, grab=fake_grab)
        for _ in range(4):
            share.capture_once()
        shots = [f for f in os.listdir(self.tmp) if f.endswith(".png")]
        self.assertEqual(len(shots), 2)

    def test_loop_captures_more_than_once(self):
        share = LiveShare(directory=self.tmp, interval=0.2, grab=fake_grab)
        share.start()
        try:
            time.sleep(0.7)
        finally:
            share.stop()
        self.assertGreaterEqual(share.count, 2)


if __name__ == "__main__":
    unittest.main()
