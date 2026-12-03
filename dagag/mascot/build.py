"""Terminalbilden ur pixeldata, ren Python (ingen Pillow).

Gör samma sak som tools/make_mascot_frames.py + tools/_quad.py/_safe.py: beskär till det som syns,
slå ihop varannan rad (vhalf), dela i 2x2-celler och välj bland de säkra tecknen ` ▀▄▌▐█` med fg/bg.
Ut kommer en post i exakt det format som `frames_data` har: en lista med en bytes per cellrad,
varje cell = tecken*36 + fg*6 + bg. Se docs/POSER-API.md.
"""

from __future__ import annotations

from dagag.mascot.frames_data import GLYPHS, PALETTE

W, H = 200, 150
# Rader av 2x2-masker över (UL, UR, LL, LR) i samma ordning som tools/_safe.py.
_MASKS = ((0b0000, " "), (0b0011, "▀"), (0b1100, "▄"), (0b1111, "█"), (0b0101, "▌"), (0b1010, "▐"))
_NPAL = len(PALETTE)


def _luma(c: tuple[int, int, int]) -> int:
    """Pillows 'L'-omvandling (ITU-R 601-2), heltal."""
    return (c[0] * 19595 + c[1] * 38470 + c[2] * 7471 + 0x8000) >> 16


def _bbox(rows: list[list[int]]) -> tuple[int, int, int, int]:
    """Som `getbbox()` på bilden där ljusstyrka > 40 är synlig. Tom bild ger hela bilden (som ett fel hade)."""
    vis = [_luma(c) > 40 for c in PALETTE]
    ys = [y for y, r in enumerate(rows) if any(vis[v] for v in r)]
    if not ys:
        raise ValueError("posen är tom")
    xs = [x for r in rows for x, v in enumerate(r) if vis[v]]
    return min(xs), ys[0], max(xs) + 1, ys[-1] + 1


_M = (1 << 64) - 1
_P1, _P2, _P5 = 11400714785074694791, 14029467366897019727, 2870177450012600261


def tuple_hash64(items: tuple[int, ...]) -> int:
    """CPython 3.8+:s tuple-hash på 64 bitar (xxHash-varianten), osignerad. Heltal hashar till sig själva."""
    acc = _P5
    for v in items:
        acc = (acc + (v & _M) * _P2) & _M
        acc = ((acc << 31) | (acc >> 33)) & _M
        acc = (acc * _P1) & _M
    acc = (acc + (len(items) ^ (_P5 ^ 3527539))) & _M
    return 1546275796 if acc == _M else acc


_HASH = tuple(tuple_hash64(c) for c in PALETTE)


def _set_order(q: list[int]) -> list[int]:
    """Palettindexen i q i den ordning `set` av motsvarande RGB-tuplar itererar (tabell med 8 platser, högst
    4 element, så ingen omhashning). Originalverktyget (tools/_safe.py) lät `set` avgöra vid lika fel, och
    frames_data ska bli byte för byte lika, så ordningen efterbildas här utan att vara beroende av plattformens
    hash (32-bitars Python hashar annorlunda).
    """
    table: list[int | None] = [None] * 8
    for v in q:
        h = _HASH[v]
        i, perturb = h & 7, h
        while table[i] is not None and table[i] != v:
            perturb >>= 5
            i = (i * 5 + 1 + perturb) & 7
        table[i] = v
    return [v for v in table if v is not None]


def _cell(q: list[int]) -> tuple[int, int, int]:
    """(tecken-index, fg, bg) för en cell med pixlarna (UL, UR, LL, LR) som palettindex.

    Samma val som tools/_safe.py: minsta kvadratfel mot de fyra pixlarna, +1500 för varje pixel som skulle
    bli mörkare än originalet (så att ljusa konturer bevaras). Lika fel: första kombinationen vinner,
    med färgerna i den ordning Pythons `set` av RGB-tuplar ger dem (se `_set_order`).
    """
    cols = _set_order(q)
    best = None
    for mask, ch in _MASKS:
        for fg in cols:
            for bg in cols:
                err = 0
                for k in range(4):
                    d = fg if (mask >> k) & 1 else bg
                    err += sum((a - b) ** 2 for a, b in zip(PALETTE[d], PALETTE[q[k]]))
                    if q[k] > d:
                        err += 1500
                if best is None or err < best[0]:
                    best = (err, GLYPHS.index(ch), fg, bg)
    return best[1:]  # type: ignore[index]


def build_frame(pixels: list[int] | tuple[int, ...]) -> list[bytes]:
    """200x150 palettindex (rad för rad) -> cellrader som i frames_data."""
    if len(pixels) != W * H:
        raise ValueError("pixels måste ha %d värden" % (W * H))
    rows = [list(pixels[y * W:(y + 1) * W]) for y in range(H)]
    x0, y0, x1, y1 = _bbox(rows)
    rows = [r[x0:x1] for r in rows[y0:y1]]
    w, h = len(rows[0]), len(rows)
    w += w % 2
    h += h % 2
    rows = [r + [0] * (w - len(r)) for r in rows] + [[0] * w] * (h - len(rows))
    # vhalf: ljusaste (högsta index) av två rader; udda antal rader fylls med bakgrund
    half = [[max(a, b) for a, b in zip(rows[y], rows[y + 1])] for y in range(0, h, 2)]
    if len(half) % 2:
        half.append([0] * w)
    out = []
    for y in range(0, len(half), 2):
        out.append(bytes(
            _pack(_cell([half[y][x], half[y][x + 1], half[y + 1][x], half[y + 1][x + 1]]))
            for x in range(0, w, 2)))
    return out


def _pack(cell: tuple[int, int, int]) -> int:
    ch, fg, bg = cell
    return ch * 36 + fg * _NPAL + bg


def expand_rle(rle: list[int] | tuple[int, ...]) -> list[int]:
    out: list[int] = []
    for i in range(0, len(rle), 2):
        out.extend([rle[i]] * rle[i + 1])
    return out


def build_from_rle(rle: list[int] | tuple[int, ...]) -> list[bytes]:
    return build_frame(expand_rle(rle))
