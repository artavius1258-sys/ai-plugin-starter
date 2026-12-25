"""Live-share loop: re-capture the screen on a timer and keep the newest shot.

The loop writes a fresh PNG every ``interval`` seconds and maintains a
``latest.txt`` file pointing at the newest capture, so a viewer (or a bot
watching the folder) always knows which file to pick up.
"""

from __future__ import annotations

import datetime as _dt
import os
import threading
import time
from typing import Any, Callable, Dict, List, Optional

from .tool import Param, Tool, ToolError

DEFAULT_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "ai-plugin-starter-shots")
LATEST = "latest.txt"
MAX_SHOTS = 10


def _dir(directory: Optional[str]) -> str:
    path = directory or os.environ.get("SCREENSHOT_DIR") or DEFAULT_DIR
    os.makedirs(path, exist_ok=True)
    return path


def _grab_png(target: str) -> Dict[str, Any]:
    try:
        from PIL import ImageGrab  # lazy: Pillow is optional
    except ImportError as exc:
        raise ToolError("live_share: Pillow is required (pip install pillow)") from exc
    try:
        image = ImageGrab.grab(all_screens=True)
        image.save(target)
    except Exception as exc:
        raise ToolError(f"live_share: capture failed: {exc}") from exc
    width, height = image.size
    return {"width": width, "height": height}


class LiveShare:
    """Captures on an interval in a background thread."""

    def __init__(
        self,
        directory: Optional[str] = None,
        interval: float = 5.0,
        max_shots: int = MAX_SHOTS,
        grab: Optional[Callable[[str], Dict[str, Any]]] = None,
    ) -> None:
        self.directory = _dir(directory)
        self.interval = max(0.2, float(interval))
        self.max_shots = max(1, int(max_shots))
        self._grab = grab or _grab_png
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.count = 0
        self.last: Optional[Dict[str, Any]] = None

    # -- lifecycle ---------------------------------------------------------
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="live-share", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout)

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    # -- one capture -------------------------------------------------------
    def capture_once(self) -> Dict[str, Any]:
        stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        target = os.path.join(self.directory, f"shot-{stamp}.png")
        info = self._grab(target)
        self.count += 1
        self.last = {"path": target, "count": self.count, **info}
        with open(os.path.join(self.directory, LATEST), "w", encoding="utf-8") as fh:
            fh.write(target + "\n")
        self._prune()
        return self.last

    def _prune(self) -> None:
        shots: List[str] = sorted(
            f for f in os.listdir(self.directory)
            if f.startswith("shot-") and f.endswith(".png")
        )
        for name in shots[: max(0, len(shots) - self.max_shots)]:
            try:
                os.remove(os.path.join(self.directory, name))
            except OSError:
                pass

    # -- thread body -------------------------------------------------------
    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.capture_once()
            except ToolError:
                pass
            self._stop.wait(self.interval)


def _start(directory: Optional[str], interval: float) -> Dict[str, Any]:
    share = LiveShare(directory=directory, interval=interval)
    share.capture_once()  # fail fast if Pillow or the display is missing
    share.start()
    return {"directory": share.directory, "interval": share.interval}


live_share = Tool(
    name="live_share",
    description=(
        "Start re-capturing the screen every few seconds and keep the newest "
        "screenshot in latest.txt so it can be picked up automatically."
    ),
    fn=_start,
    params=(
        Param("directory", str, "Folder for the shots.", required=False, default=None),
        Param("interval", float, "Seconds between captures.", required=False, default=5.0),
    ),
)
