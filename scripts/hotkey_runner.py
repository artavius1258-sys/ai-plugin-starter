"""Run a small "macro" file: a sequence of clicks, waits, keys and text.

Usage:
    python scripts/hotkey_runner.py macro.json

macro.json:
[
  {"do": "click", "x": 200, "y": 120},
  {"do": "wait", "seconds": 0.5},
  {"do": "type", "text": "hello"},
  {"do": "press", "keys": "enter"},
  {"do": "scroll", "amount": -3},
  {"do": "shot", "path": "after.png"}
]

Unknown steps are an error, and the script stops at the first failing step
with the step index, so a bad macro cannot half-run silently.
"""

from __future__ import annotations

import json
import sys
import time

sys.path.insert(0, __file__.rsplit("scripts", 1)[0])

from ai_plugin_starter import Registry, SCREEN_CONTROL_TOOLS, screenshot  # noqa: E402


def _registry() -> Registry:
    r = Registry()
    for t in SCREEN_CONTROL_TOOLS:
        r.register(t)
    r.register(screenshot)
    return r


def run_steps(registry: Registry, steps, sleep=time.sleep, shot=None) -> list:
    done = []
    for i, step in enumerate(steps):
        kind = step.get("do")
        try:
            if kind == "click":
                registry.dispatch("mouse_click", {
                    "x": step["x"], "y": step["y"],
                    "button": step.get("button", "left"),
                    "clicks": step.get("clicks", 1)})
            elif kind == "move":
                registry.dispatch("mouse_move", {"x": step["x"], "y": step["y"]})
            elif kind == "type":
                registry.dispatch("type_text", {"text": step["text"]})
            elif kind == "press":
                registry.dispatch("press_keys", {"keys": step["keys"]})
            elif kind == "scroll":
                registry.dispatch("scroll", {"amount": step["amount"],
                                             "x": step.get("x"), "y": step.get("y")})
            elif kind == "wait":
                sleep(float(step.get("seconds", 0.5)))
            elif kind == "shot":
                (shot or registry.dispatch)("screenshot", {"directory": step.get("path")})
            else:
                raise ValueError(f"unknown step '{kind}'")
        except Exception as exc:
            raise RuntimeError(f"step {i} ({kind}) failed: {exc}") from exc
        done.append(i)
    return done


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print(__doc__)
        return 2
    with open(argv[0], encoding="utf-8") as fh:
        steps = json.load(fh)
    try:
        done = run_steps(_registry(), steps)
    except RuntimeError as exc:
        print(exc)
        return 1
    print(f"ran {len(done)} steps")
    return 0


if __name__ == "__main__":
    sys.exit(main())
