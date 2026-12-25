"""Share-screen helper: serves the latest screenshot so it can be opened in a browser.

Start it, then open http://127.0.0.1:8765/ to see the newest capture. POST to
/shot to take a fresh capture and be redirected straight to it.
"""

from __future__ import annotations

import http.server
import json
import socketserver
import sys
from pathlib import Path

PORT = 8765
SHOT_DIR = Path.home() / "Pictures" / "ai-plugin-starter-shots"
PAGE = Path(__file__).with_name("index.html")
MAX_SHOTS = 10


def prune_shots(directory, keep=MAX_SHOTS):
    """Delete the oldest shot-*.png files, keeping the newest ``keep``."""
    shots = sorted(Path(directory).glob("shot-*.png"))
    removed = 0
    for old in shots[: max(0, len(shots) - keep)]:
        try:
            old.unlink()
            removed += 1
        except OSError:
            pass
    return removed


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SHOT_DIR), **kwargs)

    def _newest(self):
        shots = sorted(SHOT_DIR.glob("shot-*.png"))
        return shots[-1] if shots else None

    def _redirect_to_newest(self):
        newest = self._newest()
        if newest is None:
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"No screenshots yet. POST /shot or run the screenshot tool first.")
            return
        self.send_response(302)
        self.send_header("Location", "/" + newest.name)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def _send_page(self):
        try:
            body = PAGE.read_bytes()
        except OSError:
            self.send_error(404, "index.html not found")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 - stdlib naming
        if self.path in ("/", "/index.html"):
            self._send_page()
            return
        super().do_GET()

    def do_POST(self):  # noqa: N802 - stdlib naming
        if self.path != "/shot":
            self.send_error(404, "unknown endpoint")
            return
        try:
            from ai_plugin_starter.screen import _grab

            info = _grab(str(SHOT_DIR))
            prune_shots(SHOT_DIR)
        except Exception as exc:
            body = json.dumps({"ok": False, "error": str(exc)}).encode()
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.headers.get("Accept", "").startswith("text/html"):
            self.send_response(303)
            self.send_header("Location", "/" + Path(info["path"]).name)
            self.end_headers()
            return

        body = json.dumps({"ok": True, **info}).encode()
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # keep the console quiet
        pass


def main() -> int:
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
        print(f"Serving {SHOT_DIR} on http://127.0.0.1:{PORT}/")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
