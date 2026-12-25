# ai-plugin-starter

[![Tests](https://github.com/artavius1258-sys/ai-plugin-starter/actions/workflows/tests.yml/badge.svg)](https://github.com/artavius1258-sys/ai-plugin-starter/actions/workflows/tests.yml)

Starter repository for building useful AI plugins and integrations.

A small, dependency-free Python toolkit for writing AI plugin "tools" that are
safe to call from an agent: strict argument validation, structured results,
JSON-Schema export (so the same tool works with any LLM provider), and a
built-in test suite.

## Layout

```
ai_plugin_starter/
  __init__.py      public exports
  tool.py          Tool base class, ToolError, schema export
  registry.py      Registry: register, lookup, dispatch, schema list
  builtin.py       example tools (text stats, word count, slugify)
  screen.py        screenshot tool (one capture to a PNG)
  live_share.py    LiveShare: timed re-capture + latest.txt pointer
  screen_control.py  mouse/keyboard tools (pyautogui)
  control.py       ControlBridge: queue, audit log, pause switch
tests/
  test_tool.py     unit tests
  test_registry.py
  test_builtin.py
  test_screen.py
  test_live_share.py
  test_screen_control.py
  test_control.py  the bridge: queue, audit, pause
  test_scripts.py  the scripts/ helpers
  test_serve.py    the browser Capture page and /shot endpoint
serve.py           local web page with a Capture button
index.html         the page itself
main.py            runnable demo: dispatch a couple of calls
scripts/
  screen_cli.py    run one screen action from the command line
  hotkey_runner.py run a JSON macro of clicks/keys/waits
  watch_fill.py    fill a form from a JSON plan
  screenshot_watch.py  save a shot when the screen changes
  serve_task.py    install/remove the Windows logon task for serve.py
```

## Quick start

```bash
python main.py
python -m unittest discover -s tests -v
```

```python
from ai_plugin_starter import Registry, tool

registry = Registry()

@tool(name="greet", description="Greet someone by name")
def greet(name: str) -> dict:
    return {"message": f"Hello, {name}!"}

registry.register(greet)
print(registry.dispatch("greet", {"name": "Ada"}))
print(registry.schemas())
```

## Screen capture

The screen tools need [Pillow](https://pillow.readthedocs.io/) and a display:

```bash
pip install pillow
```

### `screenshot` — one capture

Takes a single shot of every monitor and returns where it went.

```python
from ai_plugin_starter import Registry, screenshot

registry = Registry()
registry.register(screenshot)
print(registry.dispatch("screenshot", {}))
# {'path': '.../shot-20260101-142011-123456.png', 'width': 1920, 'height': 1080, 'platform': 'Windows'}
```

Pass `{"directory": "..."}` to choose the folder; otherwise it uses
`$SCREENSHOT_DIR` or `~/Pictures/ai-plugin-starter-shots`.

### `live_share` — re-capture on a timer

Starts a background thread that re-captures every `interval` seconds (default
5) and rewrites `latest.txt` in the shots folder to point at the newest PNG,
so a viewer always knows which file to pick up. Old shots are pruned to
`max_shots` (default 10).

```python
from ai_plugin_starter import live_share

print(live_share(directory=None, interval=5.0))   # {'directory': ..., 'interval': 5.0}
```

Or drive it directly:

```python
from ai_plugin_starter import LiveShare

share = LiveShare(interval=2.0, max_shots=20)
share.start()
...
share.stop()
```

## The Capture page

`serve.py` is a tiny local web server that puts a **Capture** button in the
browser:

```bash
python serve.py          # http://127.0.0.1:8765/
```

- **Capture** (or press `c`) POSTs to `/shot`, which takes a fresh screenshot
  and returns `{"ok": true, "path": ..., "width": ..., "height": ...}`; the
  page swaps in the new image with a cache-buster so a repeat capture never
  shows a stale frame.
- **Auto** re-captures every 250 ms; turning it off, or pressing Capture by
  hand, stops the timer. A `busy` guard means a slow capture never stacks up
  requests, and the status line keeps the last real reading instead of
  flickering to `capturing…`.
- After each capture the server prunes the shots folder to the newest 10 PNGs,
  so leaving Auto on does not fill the disk.
- If Pillow or the display is missing, `/shot` answers `500` with
  `{"ok": false, "error": "..."}` and the page shows the message in red
  instead of failing silently.

`POST /shot` with `Accept: text/html` redirects straight to the new PNG, so a
plain HTML form works too.

## Screen control

Six more tools let a caller drive the mouse and keyboard. They need
[pyautogui](https://pyautogui.readthedocs.io/):

```bash
pip install pyautogui
```

| Tool | Parameters | Does |
|---|---|---|
| `screen_size` | — | primary screen size in pixels |
| `mouse_move` | `x`, `y` | move the pointer |
| `mouse_click` | `x`, `y`, `button` (left/right/middle), `clicks` | click at a position |
| `type_text` | `text`, `interval` | type at the current focus |
| `press_keys` | `keys` (`"enter"`, `"ctrl+c"`) | press a key or chord |
| `scroll` | `amount`, optional `x`, `y` | scroll the wheel |

```python
from ai_plugin_starter import Registry, SCREEN_CONTROL_TOOLS

registry = Registry()
for t in SCREEN_CONTROL_TOOLS:
    registry.register(t)
print(registry.dispatch("screen_size", {}))
registry.dispatch("mouse_click", {"x": 640, "y": 360})
```

`FAILSAFE` is on: shove the mouse into a screen corner and pyautogui aborts the
action. These tools move a real cursor and type real keys, so anything wired to
them should ask before acting.

## Control bridge

`serve.py` also exposes a queue so something else (a script, a shortcut, an
agent) can ask for a screen action over HTTP. `POST /control` validates the
action against the same tool schemas, queues it, and a worker thread runs it
one at a time:

```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"action":"mouse_move","arguments":{"x":500,"y":300}}' \
  http://127.0.0.1:8765/control
# {"ok": true, "queued": 0, "action": "mouse_move"}
```

| Method | Path | Does |
|---|---|---|
| GET | `/control` | `paused`, `pending`, last 10 results |
| POST | `/control` | queue one action (whitelist: the six screen-control tools) |
| POST | `/control/pause` | hold the queue without losing it |
| POST | `/control/resume` | let it continue |

Every action is written to `control-audit.jsonl` in the shots folder before it
runs and again when it finishes, so there is a record of what was asked for and
what happened. Unknown actions and bad arguments are rejected with `400` before
they reach the OS. `ControlBridge` in `ai_plugin_starter/control.py` is the
piece behind the endpoints, and it can be used directly from Python without the
server.

## Adding a tool

Subclass `Tool` (or use the `@tool` decorator) and declare typed parameters.
`Registry.dispatch` validates arguments against the declared schema and raises
`ToolError` with a readable message on bad input, so an agent can recover
instead of crashing.

## Tests

```bash
python -m unittest discover -s tests -v
```

CI runs the same suite on Python 3.10–3.13 plus a `pytest` job, on every push
and pull request.
