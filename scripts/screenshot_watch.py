"""Watch the screen for changes and save a shot when something moves.

Usage:
    python scripts/screenshot_watch.py --interval 2 --out shots/

Every ``interval`` seconds a screenshot is taken and compared with the previous
one (Pillow). If the images differ by more than ``--threshold`` percent of
pixels, the new frame is saved to the output folder with a timestamp. Quiet
stretches save nothing, so you get a film of what changed rather than a pile of
identical frames.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
import time

sys.path.insert(0, __file__.rsplit("scripts", 1)[0])


def diff_percent(a, b) -> float:
    """Percentage of pixels that differ between two same-size images."""
    from PIL import ImageChops

    if a.size != b.size:
        return 100.0
    diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    # count pixels that differ at all: the bounding box of the difference is
    # cheap, and histograming the grayscale diff avoids per-pixel Python loops
    total = a.size[0] * a.size[1]
    if not total:
        return 0.0
    gray = diff.convert("L")
    hist = gray.histogram()
    unchanged = hist[0]
    return 100.0 * (total - unchanged) / total


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Save a shot when the screen changes")
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--threshold", type=float, default=1.0, help="percent of pixels")
    parser.add_argument("--out", default="shots")
    parser.add_argument("--max", type=int, default=100, help="stop after this many saved shots")
    args = parser.parse_args(argv)

    try:
        from PIL import ImageGrab
    except ImportError:
        print("Pillow is required: pip install pillow")
        return 1

    os.makedirs(args.out, exist_ok=True)
    previous = None
    saved = 0
    print(f"watching every {args.interval}s, threshold {args.threshold}% -> {args.out}")

    try:
        while saved < args.max:
            frame = ImageGrab.grab(all_screens=True)
            changed = previous is None or diff_percent(previous, frame) > args.threshold
            if changed:
                stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                target = os.path.join(args.out, f"change-{stamp}.png")
                frame.save(target)
                saved += 1
                print(f"saved {target}")
                previous = frame
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print(f"\nstopped after {saved} saved shots")
    return 0


if __name__ == "__main__":
    sys.exit(main())
