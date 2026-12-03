"""Dagag-kantarellen i terminalen (CONTRACT.md sektion 13).

Alla 48 poser är förrenderade från pixelbilderna (tools/make_mascot_frames.py) till
celler med bara ▀▄▌▐█ och mellanslag, i 24-bitars färg. Visas bara när stdout är en
TTY, aldrig med --json, inte med NO_COLOR (bilden är meningslös utan färg), inte om
terminalen är för smal, och stängs av med --no-mascot eller DAGAG_NO_MASCOT=1.
"""

from __future__ import annotations

import base64
import functools
import json
import os
import shutil
import zlib
from typing import Mapping, TextIO

from dagag.mascot import frames_data, overrides
from dagag.mascot.poses import DEFAULT_POSE

_RESET = "\x1b[0m"


@functools.lru_cache(maxsize=1)
def _frames() -> dict[str, list[bytes]]:
    raw = zlib.decompress(base64.b64decode("".join(frames_data.DATA)))
    return {name: [bytes.fromhex(r) for r in rows] for name, rows in json.loads(raw).items()}


def _override(name: str) -> list[bytes] | None:
    """Poseditorns ändrade bild i <DATA_DIR>/poses/<namn>.frame. Saknas den eller är den trasig: None."""
    try:
        return overrides.load_frame(name)
    except Exception:  # terminalbilden får aldrig stoppa ett kommando
        return None


def cells(pose: str) -> list[list[tuple[str, tuple, tuple]]]:
    """Posen som rader av (tecken, förgrund, bakgrund). Okänd pose ger `content`."""
    f = _frames()
    name = pose if f.get(pose) else DEFAULT_POSE
    rows = _override(name) or f[name]
    pal, gl = frames_data.PALETTE, frames_data.GLYPHS
    return [[(gl[b // 36], pal[(b // 6) % 6], pal[b % 6]) for b in r] for r in rows]


def size(pose: str) -> tuple[int, int]:
    """(kolumner, rader)."""
    c = cells(pose)
    return (len(c[0]) if c else 0, len(c))


def render(pose: str) -> str:
    bg0 = frames_data.PALETTE[0]
    out = []
    for row in cells(pose):
        s, last = [], None
        for ch, fg, bg in row:
            if ch == " " and bg == bg0:
                if last is not None:
                    s.append(_RESET)
                    last = None
                s.append(" ")
                continue
            key = (fg, bg)
            if key != last:
                s.append("\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm" % (*fg, *bg))
                last = key
            s.append(ch)
        out.append("".join(s).rstrip(" ") + _RESET)
    return "\n".join(out)


def _columns(stream: TextIO, env: Mapping[str, str]) -> int:
    try:
        return int(env.get("COLUMNS", "")) or 0
    except ValueError:
        pass
    try:
        return os.get_terminal_size(stream.fileno()).columns
    except (AttributeError, ValueError, OSError):
        return shutil.get_terminal_size((80, 24)).columns


def should_show(stream: TextIO, no_mascot: bool = False, as_json: bool = False,
                environ: Mapping[str, str] | None = None, pose: str = DEFAULT_POSE) -> bool:
    env = os.environ if environ is None else environ
    if no_mascot or as_json or env.get("DAGAG_NO_MASCOT") == "1" or "NO_COLOR" in env:
        return False
    try:
        if not stream.isatty():
            return False
    except (AttributeError, ValueError):
        return False
    return _columns(stream, env) >= size(pose)[0] + 1


def show(stream: TextIO, pose: str, no_mascot: bool = False, as_json: bool = False,
         environ: Mapping[str, str] | None = None) -> bool:
    """Skriver kantarellen och en tom rad om den ska visas. Returnerar om den visades."""
    env = os.environ if environ is None else environ
    if not should_show(stream, no_mascot, as_json, env, pose):
        return False
    stream.write(render(pose) + "\n\n")
    return True
