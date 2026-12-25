"""A small control bridge: queue screen actions and run them one at a time.

The point of this module is safety and auditability:

* every action is validated against the same Tool schemas the agent sees,
* actions are recorded in a JSONL audit log before they run,
* only a whitelist of tool names is accepted (no arbitrary Python),
* a worker thread runs them in order so two requests cannot interleave,
* the queue can be paused (a kill switch) without losing what is queued.

``ControlBridge`` has no HTTP or GUI dependencies, so it is fully unit-testable.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import threading
from typing import Any, Dict, List, Optional

from .screen_control import SCREEN_CONTROL_TOOLS
from .tool import ToolError

ALLOWED = {t.name for t in SCREEN_CONTROL_TOOLS}
_LOGGER_LOCK = threading.Lock()


class ControlBridge:
    """Queue and run screen-control actions, with an audit log and a pause switch."""

    def __init__(
        self,
        registry,
        log_path: Optional[str] = None,
        allowed: Optional[set] = None,
    ) -> None:
        self.registry = registry
        self.allowed = set(ALLOWED if allowed is None else allowed)
        self.log_path = log_path
        self._queue: List[Dict[str, Any]] = []
        self._results: List[Dict[str, Any]] = []
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self.paused = False
        self._thread: Optional[threading.Thread] = None

    # -- lifecycle ---------------------------------------------------------
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="control-bridge", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(timeout)

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    # -- queue -------------------------------------------------------------
    def submit(self, action: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Validate and queue one action. Raises ToolError if it is not allowed."""
        if action not in self.allowed:
            raise ToolError(f"action not allowed: {action}")
        tool = self.registry.get(action)
        if tool is None:
            raise ToolError(f"unknown tool: {action}")
        cleaned = tool.validate(arguments or {})  # raises ToolError on bad args
        entry = {"action": action, "arguments": cleaned, "id": None}
        with self._lock:
            entry["id"] = len(self._queue) + len(self._results)
            self._queue.append(entry)
        self._wake.set()
        return {"queued": entry["id"], "action": action}

    def pending(self) -> int:
        with self._lock:
            return len(self._queue)

    def results(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._results)

    def pause(self) -> None:
        self.paused = True

    def resume(self) -> None:
        self.paused = False
        self._wake.set()

    # -- worker ------------------------------------------------------------
    def _run(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(0.2)
            self._wake.clear()
            while not self._stop.is_set() and not self.paused:
                with self._lock:
                    if not self._queue:
                        break
                    entry = self._queue.pop(0)
                result = self._execute(entry)
                with self._lock:
                    self._results.append(result)

    def _execute(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        started = _dt.datetime.now().isoformat(timespec="seconds")
        self._audit({"event": "run", "id": entry["id"], "action": entry["action"],
                     "arguments": entry["arguments"], "at": started})
        try:
            out = self.registry.dispatch(entry["action"], entry["arguments"])
            result = {"id": entry["id"], "action": entry["action"], "ok": True, "result": out}
        except Exception as exc:  # ToolError and anything the OS throws
            result = {"id": entry["id"], "action": entry["action"], "ok": False, "error": str(exc)}
        self._audit({"event": "done", "id": entry["id"], "ok": result["ok"],
                     "error": result.get("error")})
        return result

    def _audit(self, record: Dict[str, Any]) -> None:
        if not self.log_path:
            return
        with _LOGGER_LOCK:
            try:
                with open(self.log_path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(record) + "\n")
            except OSError:
                pass


def make_bridge(registry, log_path: Optional[str] = None) -> ControlBridge:
    """Register the screen-control tools and return a ready bridge."""
    for t in SCREEN_CONTROL_TOOLS:
        if registry.get(t.name) is None:
            registry.register(t)
    return ControlBridge(registry, log_path=log_path)
