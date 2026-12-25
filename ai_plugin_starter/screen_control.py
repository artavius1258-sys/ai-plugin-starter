"""Screen control tools: move the mouse, click, type and press keys.

Requires pyautogui (pip install pyautogui). Imported lazily so the toolkit and
its tests run without it.

Every action returns a small dict describing what was done, so a caller (or an
agent) can log and undo its reasoning.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from .tool import Param, Tool, ToolError


def _gui():
    try:
        import pyautogui  # lazy: optional dependency
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise ToolError("screen control requires pyautogui (pip install pyautogui)") from exc
    pyautogui.FAILSAFE = True  # move the mouse to a corner to abort
    pyautogui.PAUSE = 0.02
    return pyautogui


def _size() -> Dict[str, int]:
    gui = _gui()
    width, height = gui.size()
    return {"width": width, "height": height}


def _move(x: int, y: int) -> Dict[str, Any]:
    gui = _gui()
    gui.moveTo(int(x), int(y), duration=0.1)
    return {"action": "move", "x": int(x), "y": int(y)}


def _click(x: int, y: int, button: str = "left", clicks: int = 1) -> Dict[str, Any]:
    gui = _gui()
    if button not in ("left", "right", "middle"):
        raise ToolError(f"click: unknown button '{button}'")
    gui.click(int(x), int(y), clicks=int(clicks), button=button, interval=0.08)
    return {"action": "click", "x": int(x), "y": int(y), "button": button, "clicks": int(clicks)}


def _type(text: str, interval: float = 0.01) -> Dict[str, Any]:
    gui = _gui()
    gui.write(text, interval=max(0.0, float(interval)))
    return {"action": "type", "characters": len(text)}


def _press(keys: str) -> Dict[str, Any]:
    gui = _gui()
    parts = [k.strip() for k in keys.replace("+", " ").split() if k.strip()]
    if not parts:
        raise ToolError("press: no keys given")
    gui.hotkey(*parts) if len(parts) > 1 else gui.press(parts[0])
    return {"action": "press", "keys": parts}


def _scroll(amount: int, x: Optional[int] = None, y: Optional[int] = None) -> Dict[str, Any]:
    gui = _gui()
    if x is not None and y is not None:
        gui.moveTo(int(x), int(y), duration=0.05)
    gui.scroll(int(amount))
    return {"action": "scroll", "amount": int(amount)}


screen_size = Tool(
    name="screen_size",
    description="Return the size of the primary screen in pixels.",
    fn=_size,
    params=(),
)

mouse_move = Tool(
    name="mouse_move",
    description="Move the mouse pointer to a screen position.",
    fn=_move,
    params=(Param("x", int, "X in pixels."), Param("y", int, "Y in pixels.")),
)

mouse_click = Tool(
    name="mouse_click",
    description="Click the mouse at a screen position.",
    fn=_click,
    params=(
        Param("x", int, "X in pixels."),
        Param("y", int, "Y in pixels."),
        Param("button", str, "left, right or middle.", required=False, default="left"),
        Param("clicks", int, "How many clicks.", required=False, default=1),
    ),
)

type_text = Tool(
    name="type_text",
    description="Type text at the current focus.",
    fn=_type,
    params=(
        Param("text", str, "The text to type."),
        Param("interval", float, "Seconds between keystrokes.", required=False, default=0.01),
    ),
)

press_keys = Tool(
    name="press_keys",
    description="Press a key or a chord, e.g. 'enter' or 'ctrl+c'.",
    fn=_press,
    params=(Param("keys", str, "A key name, or keys joined with '+'."),),
)

scroll = Tool(
    name="scroll",
    description="Scroll the mouse wheel at an optional position.",
    fn=_scroll,
    params=(
        Param("amount", int, "Positive scrolls up, negative down."),
        Param("x", int, "Optional X in pixels.", required=False, default=None),
        Param("y", int, "Optional Y in pixels.", required=False, default=None),
    ),
)

SCREEN_CONTROL_TOOLS = (
    screen_size,
    mouse_move,
    mouse_click,
    type_text,
    press_keys,
    scroll,
)
