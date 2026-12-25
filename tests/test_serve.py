import importlib.util
import json
import os
import tempfile
import threading
import unittest
import urllib.request
from unittest import mock
from http.server import HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location("serve", os.path.join(ROOT, "serve.py"))
serve = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(serve)


class ServeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        serve.SHOT_DIR = serve.Path(self.tmp)
        from ai_plugin_starter import Registry
        from ai_plugin_starter.control import make_bridge

        self.server = HTTPServer(("127.0.0.1", 0), serve.Handler)
        self.server.bridge = make_bridge(Registry())
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def test_root_serves_capture_page(self):
        with urllib.request.urlopen(self.url("/")) as resp:
            body = resp.read().decode()
        self.assertEqual(resp.status, 200)
        self.assertIn('id="capture"', body)
        self.assertIn("fetch('/shot'", body)

    def test_control_get_reports_bridge_state(self):
        with urllib.request.urlopen(self.url("/control")) as resp:
            self.assertEqual(resp.status, 200)
            payload = json.loads(resp.read().decode())
        self.assertTrue(payload["ok"])
        self.assertIn("paused", payload)

    def test_control_post_without_bridge_is_503(self):
        self.server.bridge = None
        req = urllib.request.Request(self.url("/control"),
                                     data=json.dumps({"action": "screen_size"}).encode(),
                                     method="POST")
        try:
            urllib.request.urlopen(req)
            self.fail("expected 503")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 503)

    def test_control_post_bad_json_is_400(self):
        req = urllib.request.Request(self.url("/control"), data=b"not json", method="POST")
        try:
            urllib.request.urlopen(req)
            self.fail("expected 400")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 400)

    def test_prune_keeps_newest_shots(self):
        for i in range(15):
            (serve.Path(self.tmp) / f"shot-20260101-0000{i:02d}.png").write_bytes(b"x")
        removed = serve.prune_shots(self.tmp, keep=10)
        self.assertEqual(removed, 5)
        left = sorted(p.name for p in serve.Path(self.tmp).glob("shot-*.png"))
        self.assertEqual(len(left), 10)
        self.assertEqual(left[0], "shot-20260101-000005.png")
        self.assertEqual(left[-1], "shot-20260101-000014.png")

    def test_prune_noop_when_under_limit(self):
        (serve.Path(self.tmp) / "shot-20260101-000000.png").write_bytes(b"x")
        self.assertEqual(serve.prune_shots(self.tmp, keep=10), 0)

    def test_post_shot_without_pillow_returns_json_error(self):
        # force the no-Pillow path regardless of whether Pillow is installed
        import ai_plugin_starter.screen as screen

        req = urllib.request.Request(self.url("/shot"), data=b"", method="POST")
        with mock.patch.dict("sys.modules", {"PIL": None, "PIL.ImageGrab": None}), \
                mock.patch.object(screen, "_grab", side_effect=screen.ToolError("screenshot: Pillow is required (pip install pillow)")):
            try:
                urllib.request.urlopen(req)
                self.fail("expected an error status")
            except urllib.error.HTTPError as exc:
                self.assertEqual(exc.code, 500)
                payload = json.loads(exc.read().decode())
                self.assertFalse(payload["ok"])
                self.assertIn("Pillow", payload["error"])


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


if __name__ == "__main__":
    unittest.main()
