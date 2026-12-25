import importlib.util
import json
import os
import tempfile
import threading
import unittest
import urllib.request
from http.server import HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location("serve", os.path.join(ROOT, "serve.py"))
serve = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(serve)


class ServeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        serve.SHOT_DIR = serve.Path(self.tmp)
        self.server = HTTPServer(("127.0.0.1", 0), serve.Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def test_root_without_shots_is_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(self.url("/"))
        self.assertEqual(ctx.exception.code, 404)

    def test_root_redirects_to_newest_shot(self):
        newest = serve.Path(self.tmp) / "shot-20260101-000000.png"
        newest.write_bytes(b"\x89PNG\r\n\x1a\n")
        # follow redirects off: check the Location header
        opener = urllib.request.build_opener(NoRedirect)
        try:
            opener.open(self.url("/"))
            self.fail("expected a redirect")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 302)
            self.assertEqual(exc.headers["Location"], "/" + newest.name)

    def test_post_shot_without_pillow_returns_json_error(self):
        req = urllib.request.Request(self.url("/shot"), data=b"", method="POST")
        try:
            urllib.request.urlopen(req)
            self.fail("expected an error status")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 500)
            payload = json.loads(exc.read().decode())
            self.assertFalse(payload["ok"])


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


if __name__ == "__main__":
    unittest.main()
