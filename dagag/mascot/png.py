"""Minimal PNG-skrivare med bara stdlib (zlib + struct). Används för poser som ändrats i poseditorn."""

from __future__ import annotations

import struct
import zlib
from typing import Sequence


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_rgba(width: int, height: int, rgba: bytes) -> bytes:
    """RGBA, 8 bitar per kanal, ingen filtrering. `rgba` = width*height*4 byte, rad för rad."""
    if width < 1 or height < 1 or len(rgba) != width * height * 4:
        raise ValueError("fel storlek på bilddata")
    stride = width * 4
    raw = b"".join(b"\x00" + rgba[y * stride:(y + 1) * stride] for y in range(height))
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + _chunk(b"IDAT", zlib.compress(raw, 9))
            + _chunk(b"IEND", b""))


def encode_indexed(width: int, height: int, pixels: Sequence[int], palette: Sequence[Sequence[int]]) -> bytes:
    """Palettindex -> RGBA-PNG. Index 0 blir helt genomskinligt (bakgrunden), övriga täckande."""
    if len(pixels) != width * height:
        raise ValueError("fel antal pixlar")
    table = [bytes((0, 0, 0, 0)) if i == 0 else bytes((*c[:3], 255)) for i, c in enumerate(palette)]
    return encode_rgba(width, height, b"".join(table[v] for v in pixels))
