"""Run screen-control actions from the command line.

Examples:
    python scripts/screen_cli.py size
    python scripts/screen_cli.py move 640 360
    python scripts/screen_cli.py click 640 360
    python scripts/screen_cli.py click 640 360 --button right --clicks 2
    python scripts/screen_cli.py type "hello world"
    python scripts/screen_cli.py press ctrl+c
    python scripts/screen_cli.py scroll -5
    python scripts/screen_cli.py goto "https://example.com"   # ctrl+L, type, enter
"""

from __future__ import annotations

import argparse
import sys
import time

sys.path.insert(0, __file__.rsplit("scripts", 1)[0])

from ai_plugin_starter import Registry, SCREEN_CONTROL_TOOLS  # noqa: E402


def build() -> Registry:
    registry = Registry()
    for t in SCREEN_CONTROL_TOOLS:
        registry.register(t)
    return registry


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Screen control CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("size")

    p = sub.add_parser("move")
    p.add_argument("x", type=int)
    p.add_argument("y", type=int)

    p = sub.add_parser("click")
    p.add_argument("x", type=int)
    p.add_argument("y", type=int)
    p.add_argument("--button", default="left")
    p.add_argument("--clicks", type=int, default=1)

    p = sub.add_parser("type")
    p.add_argument("text")

    p = sub.add_parser("press")
    p.add_argument("keys")

    p = sub.add_parser("scroll")
    p.add_argument("amount", type=int)
    p.add_argument("--x", type=int)
    p.add_argument("--y", type=int)

    p = sub.add_parser("goto", help="focus the address bar, type a URL, press enter")
    p.add_argument("url")
    p.add_argument("--wait", type=float, default=0.8)

    args = parser.parse_args(argv)
    registry = build()

    if args.cmd == "size":
        return print(registry.dispatch("screen_size", {}))
    if args.cmd == "move":
        return print(registry.dispatch("mouse_move", {"x": args.x, "y": args.y}))
    if args.cmd == "click":
        return print(registry.dispatch("mouse_click", {
            "x": args.x, "y": args.y, "button": args.button, "clicks": args.clicks}))
    if args.cmd == "type":
        return print(registry.dispatch("type_text", {"text": args.text}))
    if args.cmd == "press":
        return print(registry.dispatch("press_keys", {"keys": args.keys}))
    if args.cmd == "scroll":
        return print(registry.dispatch("scroll", {"amount": args.amount, "x": args.x, "y": args.y}))
    if args.cmd == "goto":
        registry.dispatch("press_keys", {"keys": "ctrl+l"})
        time.sleep(args.wait)
        registry.dispatch("type_text", {"text": args.url})
        registry.dispatch("press_keys", {"keys": "enter"})
        return print({"action": "goto", "url": args.url})
    return 1


if __name__ == "__main__":
    sys.exit(main())
