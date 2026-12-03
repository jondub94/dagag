"""Override-filen `RUN_DIR/led_override.json` (CONTRACT.md 10): `{"mode": ..., "until_monotonic": ...}`.

Webbprocessen (datorläget) och USB-exporten skriver den; watchern läser den varje tick. `until_monotonic` är en
`time.monotonic()`-tid (samma klocka i alla processer på lådan) eller `null` = tills kabeln dras ur.
Importerar varken Flask eller något tungt, så att webbprocessen kan använda den.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

from dagag import paths
from dagag.core import atomic
from dagag.field import led as led_mod

log = logging.getLogger("dagag.field")

NAME = "led_override.json"


def path() -> Path:
    return paths.RUN_DIR / NAME


def write(mode: str, until_monotonic: float | None = None) -> bool:
    """Skriver override-filen atomiskt. Returnerar False (och loggar) om det inte gick; kastar aldrig."""
    if mode not in led_mod.MODES:
        raise ValueError(f"okänt LED-läge: {mode!r}")
    try:
        atomic.write_text(path(), json.dumps({"mode": mode, "until_monotonic": until_monotonic}) + "\n")
        return True
    except OSError as exc:
        log.warning("kan inte skriva %s: %s", path(), exc)
        return False


def read() -> dict | None:
    """{'mode', 'until'} eller None om filen saknas eller är ogiltig."""
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("mode") not in led_mod.MODES:
        return None
    until = data.get("until_monotonic")
    if until is not None and (isinstance(until, bool) or not isinstance(until, (int, float))):
        return None
    return {"mode": data["mode"], "until": until}


def remove() -> None:
    try:
        path().unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        log.warning("kan inte ta bort %s: %s", path(), exc)


def now() -> float:
    return time.monotonic()
