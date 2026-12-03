"""Poser som ändrats i poseditorn (docs/POSER-API.md).

Originalen följer med paketet (`pose_pixels.json`) och ändras aldrig. Ändringarna ligger i
`<DATA_DIR>/poses/`: `<namn>.json` ({"name", "rle", "updated"}) och den förrenderade terminalbilden
`<namn>.frame` (en rad hex per cellrad, samma bytes som en post i `frames_data`). Allt skrivs atomiskt.
Läsfunktionerna kastar aldrig: är något trasigt är svaret "ingen ändring".
"""

from __future__ import annotations

import functools
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from dagag import paths
from dagag.core import atomic
from dagag.mascot import build
from dagag.mascot import png as png_mod
from dagag.mascot.poses import POSE_NAMES

PIXELS_FILE = Path(__file__).resolve().parent / "pose_pixels.json"
NPIXELS = build.W * build.H
MAX_VALUE = 5
FILE_MODE = 0o640
DIR_MODE = 0o750
MAX_CELL = 6 * 36 - 1  # tecken*36 + fg*6 + bg
MAX_LAYERS = 8
TRANSPARENT = 255  # bara på lager ovanpå bakgrunden: pixeln släpper igenom det som ligger under
LAYER_NAME_MAX = 24


def poses_dir() -> Path:
    return paths.get("DATA_DIR") / "poses"


# --- originalen -------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def _pixels() -> dict:
    return json.loads(PIXELS_FILE.read_text(encoding="utf-8"))


def palette() -> list[list[int]]:
    return [list(c) for c in _pixels()["palette"]]


def original_rle(name: str) -> list[int]:
    for p in _pixels()["poses"]:
        if p["name"] == name:
            return list(p["rle"])
    raise KeyError(name)


# --- validering -------------------------------------------------------------------------------------

def validate_name(name: object) -> str:
    if not isinstance(name, str) or name not in POSE_NAMES:
        raise ValueError("okänd pose")
    return name


def validate_rle(rle: object) -> list[int]:
    """Jämnt antal heltal (värde, längd, ...), värden 0-5, längder >= 1, summan exakt 30000."""
    if not isinstance(rle, list) or not rle:
        raise ValueError("rle måste vara en lista")
    if len(rle) % 2:
        raise ValueError("rle måste ha jämnt antal tal")
    if any(type(v) is not int for v in rle):
        raise ValueError("rle får bara innehålla heltal")
    total = 0
    for i in range(0, len(rle), 2):
        if not 0 <= rle[i] <= MAX_VALUE:
            raise ValueError("pixelvärden måste vara 0-%d" % MAX_VALUE)
        if rle[i + 1] < 1:
            raise ValueError("längder måste vara minst 1")
        total += rle[i + 1]
        if total > NPIXELS:
            break
    if total != NPIXELS:
        raise ValueError("pixlarna måste vara exakt %d" % NPIXELS)
    return list(rle)


def validate_layer_rle(rle: object) -> list[int]:
    """Som validate_rle, men värdet 255 (genomskinlig) är också tillåtet."""
    if not isinstance(rle, list) or not rle:
        raise ValueError("lagrets rle måste vara en lista")
    if len(rle) % 2:
        raise ValueError("lagrets rle måste ha jämnt antal tal")
    if any(type(v) is not int for v in rle):
        raise ValueError("lagrets rle får bara innehålla heltal")
    total = 0
    for i in range(0, len(rle), 2):
        if not (0 <= rle[i] <= MAX_VALUE or rle[i] == TRANSPARENT):
            raise ValueError("lagrets pixelvärden måste vara 0-%d eller %d" % (MAX_VALUE, TRANSPARENT))
        if rle[i + 1] < 1:
            raise ValueError("längder måste vara minst 1")
        total += rle[i + 1]
        if total > NPIXELS:
            break
    if total != NPIXELS:
        raise ValueError("lagrets pixlar måste vara exakt %d" % NPIXELS)
    return list(rle)


def clean_layer_name(name: object) -> str:
    """Namnet utan styrtecken, trimmat. Längre än 24 tecken eller tomt är fel."""
    if not isinstance(name, str):
        raise ValueError("lagrets namn måste vara text")
    text = "".join(ch for ch in name if ch.isprintable()).strip()
    if not text:
        raise ValueError("lagrets namn är tomt")
    if len(text) > LAYER_NAME_MAX:
        raise ValueError("lagrets namn får vara högst %d tecken" % LAYER_NAME_MAX)
    return text


def validate_layers(layers: object) -> list[dict]:
    """1-8 lager, nederst först: [{"name", "visible", "rle"}]. Returnerar en rengjord kopia."""
    if not isinstance(layers, list) or not 1 <= len(layers) <= MAX_LAYERS:
        raise ValueError("layers måste vara en lista med 1-%d lager" % MAX_LAYERS)
    out = []
    for lay in layers:
        if not isinstance(lay, dict) or type(lay.get("visible")) is not bool:
            raise ValueError("varje lager måste vara ett objekt med visible (true/false)")
        out.append({"name": clean_layer_name(lay.get("name")), "visible": lay["visible"],
                    "rle": validate_layer_rle(lay.get("rle"))})
    return out


def flatten(layers: list[dict]) -> list[int]:
    """Plattar ihop synliga lager uppifrån och ner. Genomskinligt visar det under, helt genomskinligt blir 0."""
    flat = [TRANSPARENT] * NPIXELS
    for lay in reversed(layers):
        if not lay["visible"]:
            continue
        px = build.expand_rle(lay["rle"])
        for i in range(NPIXELS):
            if flat[i] == TRANSPARENT and px[i] != TRANSPARENT:
                flat[i] = px[i]
    return [0 if v == TRANSPARENT else v for v in flat]


def validate_frame(rows: object) -> list[bytes]:
    if not isinstance(rows, list) or not rows or not all(isinstance(r, bytes) and r for r in rows):
        raise ValueError("tom bild")
    if len({len(r) for r in rows}) != 1 or any(b > MAX_CELL for r in rows for b in r):
        raise ValueError("trasig bild")
    return rows


# --- filer ------------------------------------------------------------------------------------------

def _json_path(name: str) -> Path:
    return poses_dir() / (validate_name(name) + ".json")


def _frame_path(name: str) -> Path:
    return poses_dir() / (validate_name(name) + ".frame")


def load_rle(name: str) -> list[int] | None:
    """Den ändrade posens rle, eller None om ingen (giltig) ändring finns."""
    try:
        data = json.loads(_json_path(name).read_text(encoding="utf-8"))
        if data.get("name") != name:
            return None
        return validate_rle(data.get("rle"))
    except (OSError, ValueError, AttributeError):
        return None


def _layers_path(name: str) -> Path:
    return poses_dir() / (validate_name(name) + ".layers.json")


def load_layers(name: str) -> list[dict] | None:
    """De sparade lagren, eller None om de saknas, är trasiga eller inte längre stämmer med den sparade bilden."""
    rle = load_rle(name)
    if rle is None:
        return None
    try:
        data = json.loads(_layers_path(name).read_text(encoding="utf-8"))
        if data.get("name") != name:
            return None
        layers = validate_layers(data.get("layers"))
    except (OSError, ValueError, AttributeError):
        return None
    if flatten(layers) != build.expand_rle(rle):
        return None
    return layers


def load_frame(name: str) -> list[bytes] | None:
    """Den förrenderade terminalbilden för en ändrad pose, eller None om den saknas eller är trasig."""
    try:
        text = _frame_path(name).read_text(encoding="ascii")
        return validate_frame([bytes.fromhex(line) for line in text.split("\n") if line])
    except (OSError, ValueError):
        return None


def is_edited(name: str) -> bool:
    return load_rle(name) is not None


def current_rle(name: str) -> list[int]:
    return load_rle(name) or original_rle(name)


def save(name: str, rle: object, now: datetime | None = None, layers: object = None) -> bool:
    """Sparar en ändring. Är den identisk med originalet tas ändringen bort i stället.

    Med `layers` (se validate_layers) sparas lagren också, och sammanplattningen av de synliga lagren måste vara
    exakt `rle`. En enda lager-pose som är identisk med originalet räknas som oändrad.

    Returnerar om posen är ändrad efteråt. Kastar ValueError vid ogiltig indata, OSError om disken säger nej.
    """
    name = validate_name(name)
    rle = validate_rle(rle)
    pixels = build.expand_rle(rle)
    if layers is not None:
        layers = validate_layers(layers)
        if flatten(layers) != pixels:
            raise ValueError("lagren stämmer inte med bilden (rle)")
    if pixels == build.expand_rle(original_rle(name)) and (layers is None or len(layers) == 1):
        reset(name)
        return False
    frame = build.build_frame(pixels)
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    d = poses_dir()
    d.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
    atomic.write_text(_frame_path(name), "\n".join(r.hex() for r in frame) + "\n", FILE_MODE)
    if layers is not None:
        atomic.write_text(_layers_path(name),
                          json.dumps({"name": name, "layers": layers, "updated": stamp}, separators=(",", ":")) + "\n",
                          FILE_MODE)
    else:
        _unlink(_layers_path(name))
    atomic.write_text(_json_path(name),
                      json.dumps({"name": name, "rle": rle, "updated": stamp}, separators=(",", ":")) + "\n",
                      FILE_MODE)
    return True


def _unlink(path: Path) -> None:
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


def reset(name: str) -> None:
    """Tar bort ändringen (om det finns någon). Bilden först, så att terminalen aldrig visar en gammal bild."""
    for path in (_frame_path(name), _json_path(name), _layers_path(name)):
        _unlink(path)
    if poses_dir().is_dir():
        atomic.fsync_dir(poses_dir())


def png(name: str) -> bytes | None:
    """PNG av den ändrade posen (index 0 genomskinligt), eller None om posen inte är ändrad."""
    rle = load_rle(name)
    if rle is None:
        return None
    return png_mod.encode_indexed(build.W, build.H, build.expand_rle(rle), palette())
