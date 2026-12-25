import json
import os
import tempfile
import threading
import time
import unittest

from ai_plugin_starter import Param, Registry, Tool
from ai_plugin_starter.control import ControlBridge, make_bridge


def fake_tool(name, calls):
    def fn(x: int = 0) -> dict:
        calls.append((name, x))
        return {"name": name, "x": x}

    return Tool(
        name=name,
        description=name,
        fn=fn,
        params=(Param("x", int, "value", required=False, default=0),),
    )


class ControlBridgeTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.reg = Registry()
        self.reg.register(fake_tool("mouse_move", self.calls))
        self.tmp = tempfile.mkdtemp()
        self.log = os.path.join(self.tmp, "audit.jsonl")
        self.bridge = ControlBridge(self.reg, log_path=self.log, allowed={"mouse_move"})

    def test_submit_rejects_unknown_action(self):
        with self.assertRaises(Exception):
            self.bridge.submit("rm_rf", {})

    def test_submit_rejects_bad_arguments(self):
        with self.assertRaises(Exception):
            self.bridge.submit("mouse_move", {"x": "not an int"})

    def test_submit_queues_valid_action(self):
        out = self.bridge.submit("mouse_move", {"x": 5})
        self.assertEqual(out["action"], "mouse_move")
        self.assertEqual(self.bridge.pending(), 1)

    def test_worker_runs_queued_action(self):
        self.bridge.submit("mouse_move", {"x": 7})
        self.bridge.start()
        try:
            for _ in range(40):
                if self.bridge.results():
                    break
                time.sleep(0.05)
        finally:
            self.bridge.stop()
        self.assertEqual(self.calls, [("mouse_move", 7)])
        res = self.bridge.results()[0]
        self.assertTrue(res["ok"])

    def test_pause_holds_the_queue(self):
        self.bridge.pause()
        self.bridge.submit("mouse_move", {"x": 9})
        self.bridge.start()
        try:
            time.sleep(0.4)
            self.assertEqual(self.calls, [])
            self.assertEqual(self.bridge.pending(), 1)
            self.bridge.resume()
            for _ in range(40):
                if self.bridge.results():
                    break
                time.sleep(0.05)
        finally:
            self.bridge.stop()
        self.assertEqual(self.calls, [("mouse_move", 9)])

    def test_audit_log_records_run_and_done(self):
        self.bridge.submit("mouse_move", {"x": 3})
        self.bridge.start()
        try:
            for _ in range(40):
                if self.bridge.results():
                    break
                time.sleep(0.05)
        finally:
            self.bridge.stop()
        with open(self.log, encoding="utf-8") as fh:
            lines = [json.loads(line) for line in fh]
        events = [l["event"] for l in lines]
        self.assertIn("run", events)
        self.assertIn("done", events)

    def test_failing_action_is_recorded_not_raised(self):
        def boom(x: int = 0) -> dict:
            raise RuntimeError("nope")

        self.reg.register(Tool(name="boom", description="b", fn=boom,
                               params=(Param("x", int, "v", required=False, default=0),)))
        bridge = ControlBridge(self.reg, log_path=self.log, allowed={"boom"})
        bridge.submit("boom", {})
        bridge.start()
        try:
            for _ in range(40):
                if bridge.results():
                    break
                time.sleep(0.05)
        finally:
            bridge.stop()
        res = bridge.results()[0]
        self.assertFalse(res["ok"])
        self.assertIn("nope", res["error"])

    def test_make_bridge_registers_screen_tools(self):
        reg = Registry()
        bridge = make_bridge(reg)
        self.assertIsNotNone(reg.get("mouse_click"))
        self.assertIsNotNone(bridge)


if __name__ == "__main__":
    unittest.main()
