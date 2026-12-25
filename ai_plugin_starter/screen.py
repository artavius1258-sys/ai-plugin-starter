"""Screen capture tools: grab a screenshot and describe where it was saved.

Uses only the standard library plus Pillow (optional dependency) so the tools
can be imported and unit-tested without a display.
"""

from __future__ import annotations

import datetime as _dt
import os
import platform
from typing import Any, Dict, Optional

from .tool import Param, Tool, ToolError

DEFAULT_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "ai-plugin-starter-shots")


def _save_dir(directory: Optional[str]) -> str:
    path = directory or os.environ.get("SCREENSHOT_DIR") or DEFAULT_DIR
    os.makedirs(path, exist_ok=True)
    return path


def _grab(directory: Optional[str]) -> Dict[str, Any]:
    """Take one screenshot and return its path and size."""
    try:
        from PIL import ImageGrab  # imported lazily: Pillow is optional
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise ToolError(
            "screenshot: Pillow is required (pip install pillow)"
        ) from exc

    path = _save_dir(directory)
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    target = os.path.join(path, f"shot-{stamp}.png")

    try:
        image = ImageGrab.grab(all_screens=True)
        image.save(target)
    except Exception as exc:  # pragma: no cover - platform dependent
        raise ToolError(f"screenshot: capture failed: {exc}") from exc

    width, height = image.size
    return {
        "path": target,
        "width": width,
        "height": height,
        "platform": platform.system(),
    }


screenshot = Tool(
    name="screenshot",
    description="Capture the whole screen (all monitors) to a PNG file and return its path.",
    fn=_grab,
    params=(
        Param(
            "directory",
            str,
            "Folder to write the PNG into. Defaults to ~/Pictures/ai-plugin-starter-shots.",
            required=False,
            default=None,
        ),
    ),
)
