"""Share-screen helper: serves the latest screenshot so it can be opened in a browser.

Start it, then call the ``screenshot`` tool (or POST to /shot) to refresh the
image. Open http://127.0.0.1:8765/ to see the newest capture.
"""

from __future__ import annotations

import http.server
import socketserver
import sys
from pathlib import Path

PORT = 8765
SHOT_DIR = Path.home() / "Pictures" / "ai-plugin-starter-shots"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SHOT_DIR), **kwargs)

    def do_GET(self):  # noqa: N802 - stdlib naming
        if self.path in ("/", "/index.html"):
            latest = sorted(SHOT_DIR.glob("shot-*.png"))
            if not latest:
                self.send_response(404)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"No screenshots yet. Run the screenshot tool first.")
                return
            self.send_response(302)
            self.send_header("Location", "/" + latest[-1].name)
            self.end_headers()
            return
        super().do_GET()

    def log_message(self, fmt, *args):  # keep the console quiet
        pass


def main() -> int:
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
        print(f"Serving {SHOT_DIR} on http://127.0.0.1:{PORT}/")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
