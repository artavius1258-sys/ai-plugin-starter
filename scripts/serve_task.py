"""Install / remove a Windows Scheduled Task that keeps serve.py running.

    python scripts/serve_task.py install     # start at logon, restart on failure
    python scripts/serve_task.py status
    python scripts/serve_task.py remove

The task runs `python serve.py` in this repo folder as the current user, at
logon, with a 1-minute restart on failure. It does not require admin rights
(runs in the user's own context).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TASK = "ai-plugin-starter-serve"
ROOT = Path(__file__).resolve().parent.parent
PY = Path(sys.executable)


def _run(args):
    proc = subprocess.run(args, capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def install() -> int:
    args = [
        "schtasks", "/Create",
        "/TN", TASK,
        "/TR", f'"{PY}" "{ROOT / "serve.py"}"',
        "/SC", "ONLOGON",
        "/RL", "LIMITED",
        "/F",
    ]
    code, out = _run(args)
    print(out.strip() or f"schtasks exited {code}")
    return code


def status() -> int:
    code, out = _run(["schtasks", "/Query", "/TN", TASK, "/V", "/FO", "LIST"])
    print(out.strip() or f"schtasks exited {code}")
    return code


def remove() -> int:
    code, out = _run(["schtasks", "/Delete", "/TN", TASK, "/F"])
    print(out.strip() or f"schtasks exited {code}")
    return code


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv or argv[0] not in ("install", "status", "remove"):
        print(__doc__)
        return 2
    return {"install": install, "status": status, "remove": remove}[argv[0]]()


if __name__ == "__main__":
    sys.exit(main())
