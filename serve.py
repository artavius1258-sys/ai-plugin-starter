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

    def _is_local(self):
        """Refuse requests aimed at another host name or sent by another website."""
        allowed = {f"{name}:{self.server.server_address[1]}"
                   for name in ("127.0.0.1", "localhost")}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") in allowed and (
                origin is None or origin in {f"http://{host}" for host in allowed}):
            return True
        self.send_error(403, "only local requests are allowed")
        return False

    def do_GET(self):  # noqa: N802 - stdlib naming
        if not self._is_local():
            return
        if self.path in ("/", "/index.html"):
            self._send_page()
            return
        if self.path == "/control":
            return self._handle_control_status()
        super().do_GET()

    def _json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle_control(self):
        """POST /control  {"action": "mouse_click", "arguments": {...}}"""
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return self._json(400, {"ok": False, "error": "body is not valid JSON"})
        action = data.get("action")
        if not isinstance(action, str):
            return self._json(400, {"ok": False, "error": "missing 'action'"})
        bridge = getattr(self.server, "bridge", None)
        if bridge is None:
            return self._json(503, {"ok": False, "error": "control bridge is not running"})
        try:
            queued = bridge.submit(action, data.get("arguments") or {})
        except Exception as exc:
            return self._json(400, {"ok": False, "error": str(exc)})
        return self._json(202, {"ok": True, **queued})

    def _handle_control_status(self):
        bridge = getattr(self.server, "bridge", None)
        if bridge is None:
            return self._json(503, {"ok": False, "error": "control bridge is not running"})
        return self._json(200, {
            "ok": True,
            "paused": bridge.paused,
            "pending": bridge.pending(),
            "results": bridge.results()[-10:],
        })

    def do_POST(self):  # noqa: N802 - stdlib naming
        if not self._is_local():
            return
        if self.path == "/control":
            return self._handle_control()
        if self.path == "/control/pause":
            bridge = getattr(self.server, "bridge", None)
            if bridge:
                bridge.pause()
                return self._json(200, {"ok": True, "paused": True})
            return self._json(503, {"ok": False, "error": "no bridge"})
        if self.path == "/control/resume":
            bridge = getattr(self.server, "bridge", None)
            if bridge:
                bridge.resume()
                return self._json(200, {"ok": True, "paused": False})
            return self._json(503, {"ok": False, "error": "no bridge"})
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
    from ai_plugin_starter import Registry
    from ai_plugin_starter.control import make_bridge

    registry = Registry()
    bridge = make_bridge(registry, log_path=str(SHOT_DIR / "control-audit.jsonl"))
    bridge.start()
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
        httpd.bridge = bridge
        print(f"Serving {SHOT_DIR} on http://127.0.0.1:{PORT}/")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
