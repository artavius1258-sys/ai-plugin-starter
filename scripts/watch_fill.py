"""Fill in a form by clicking a list of fields, one after another.

Usage:
    python scripts/watch_fill.py plan.json

plan.json (all coordinates are screen pixels, as reported by `screen_cli.py size`):
{
  "fields": [
    {"x": 640, "y": 360, "value": "Ada Lovelace", "clear": true},
    {"x": 640, "y": 420, "value": "ada@example.com"},
    {"x": 640, "y": 520, "value": "Hello there", "multiline": true}
  ],
  "submit": {"x": 640, "y": 600},
  "gap": 0.4
}

Each field is clicked, optionally cleared with ctrl+a + delete, then typed.
If a field has no x/y it is skipped and reported — the script never clicks
blindly. If `submit` is present it is clicked last.
"""

from __future__ import annotations

import json
import sys
import time

sys.path.insert(0, __file__.rsplit("scripts", 1)[0])

from ai_plugin_starter import Registry, SCREEN_CONTROL_TOOLS  # noqa: E402


def _registry() -> Registry:
    r = Registry()
    for t in SCREEN_CONTROL_TOOLS:
        r.register(t)
    return r


def run_plan(registry: Registry, plan: dict, sleep=time.sleep) -> dict:
    """Apply a fill plan; returns a summary of what was done and skipped."""
    gap = float(plan.get("gap", 0.4))
    done, skipped = [], []

    for i, field in enumerate(plan.get("fields", [])):
        x, y = field.get("x"), field.get("y")
        if x is None or y is None:
            skipped.append({"index": i, "reason": "no x/y"})
            continue
        registry.dispatch("mouse_click", {"x": int(x), "y": int(y)})
        sleep(gap)
        if field.get("clear", True):
            registry.dispatch("press_keys", {"keys": "ctrl+a"})
            registry.dispatch("press_keys", {"keys": "delete"})
        registry.dispatch("type_text", {"text": str(field.get("value", ""))})
        if field.get("multiline"):
            registry.dispatch("press_keys", {"keys": "enter"})
        done.append({"index": i, "x": int(x), "y": int(y)})
        sleep(gap)

    submit = plan.get("submit")
    submitted = False
    if submit and submit.get("x") is not None and submit.get("y") is not None:
        registry.dispatch("mouse_click", {"x": int(submit["x"]), "y": int(submit["y"])})
        submitted = True

    return {"filled": done, "skipped": skipped, "submitted": submitted}


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print(__doc__)
        return 2
    with open(argv[0], encoding="utf-8") as fh:
        plan = json.load(fh)
    summary = run_plan(_registry(), plan)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
