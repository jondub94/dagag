"""Ändrade poser: validering, lagring, terminalbild och PNG."""

from __future__ import annotations

import json
import struct
import zlib

import pytest

from dagag.mascot import ansi, build, overrides, png

NAME = "happy"


def edited_rle(value=3):
    """Originalet med första pixeln ändrad till `value` (giltig rle, annan bild)."""
    px = build.expand_rle(overrides.original_rle(NAME))
    px[0] = value
    return rle_of(px)


def rle_of(px):
    out = []
    for v in px:
        if out and out[-2] == v:
            out[-1] += 1
        else:
            out += [v, 1]
    return out


def decode_png(data):
    """Liten PNG-läsare för våra egna filer: RGBA, 8 bitar, filter 0. Returnerar (w, h, rgba)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, chunks = 8, []
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        assert struct.unpack(">I", data[pos + 8 + n:pos + 12 + n])[0] == zlib.crc32(kind + body) & 0xFFFFFFFF
        chunks.append((kind, body))
        pos += 12 + n
    assert [k for k, _ in chunks][0] == b"IHDR" and chunks[-1][0] == b"IEND"
    w, h, depth, ctype, comp, filt, inter = struct.unpack(">IIBBBBB", chunks[0][1])
    assert (depth, ctype, comp, filt, inter) == (8, 6, 0, 0, 0)
    raw = zlib.decompress(b"".join(b for k, b in chunks if k == b"IDAT"))
    stride = w * 4
    rows = []
    for y in range(h):
        line = raw[y * (stride + 1):(y + 1) * (stride + 1)]
        assert line[0] == 0
        rows.append(line[1:])
    return w, h, b"".join(rows)


# --- validering ------------------------------------------------------------------------------------

@pytest.mark.parametrize("rle", [
    "text", None, {}, [], [0], [0, 30000, 1], [0, 29999], [0, 30001], [6, 30000], [-1, 30000], [0, 0, 1, 30000],
    [0, -1, 1, 30001], [0, 1.0, 1, 29999], ["0", 30000], [True, 30000], [0, True], [0, 15000, 1, 15001],
    [0, 29999, 1, 1, 2],
])
def test_invalid_rle_refused(rle):
    with pytest.raises(ValueError):
        overrides.validate_rle(rle)


def test_valid_rle_accepted():
    assert overrides.validate_rle([0, 30000]) == [0, 30000]
    assert overrides.validate_rle([0, 15000, 5, 15000]) == [0, 15000, 5, 15000]
    assert overrides.validate_rle(overrides.original_rle(NAME)) == overrides.original_rle(NAME)


@pytest.mark.parametrize("name", ["nope", "", None, 3, "../happy", "happy.json", "HAPPY"])
def test_invalid_name_refused(name):
    with pytest.raises(ValueError):
        overrides.validate_name(name)
    with pytest.raises(ValueError):
        overrides.save(name, [0, 30000])


# --- lagring ---------------------------------------------------------------------------------------

def test_save_load_reset(dagag_env):
    rle = edited_rle()
    assert overrides.is_edited(NAME) is False and overrides.current_rle(NAME) == overrides.original_rle(NAME)
    assert overrides.save(NAME, rle) is True
    d = dagag_env.data / "poses"
    assert (d / "happy.json").is_file() and (d / "happy.frame").is_file()
    assert (d.stat().st_mode & 0o777) == 0o750
    meta = json.loads((d / "happy.json").read_text())
    assert meta["name"] == NAME and meta["rle"] == rle and meta["updated"].endswith("Z")
    assert overrides.load_rle(NAME) == rle and overrides.is_edited(NAME)
    assert overrides.load_frame(NAME) == build.build_from_rle(rle)
    assert sorted(p.name for p in d.iterdir()) == ["happy.frame", "happy.json"]  # inga tmp-filer kvar
    overrides.reset(NAME)
    assert not (d / "happy.json").exists() and not (d / "happy.frame").exists()
    overrides.reset(NAME)  # inget att ta bort är inget fel


def test_saving_the_original_is_a_reset(dagag_env):
    overrides.save(NAME, edited_rle())
    assert overrides.save(NAME, overrides.original_rle(NAME)) is False
    assert overrides.is_edited(NAME) is False and not (dagag_env.data / "poses" / "happy.frame").exists()
    # samma bild med annan körlängdsindelning räknas också som originalet
    assert overrides.save(NAME, rle_of(build.expand_rle(overrides.original_rle(NAME)))) is False


def test_corrupt_files_mean_no_override(dagag_env):
    d = dagag_env.data / "poses"
    d.mkdir()
    (d / "happy.json").write_text("{trasig")
    (d / "happy.frame").write_text("zz\n")
    assert overrides.load_rle(NAME) is None and overrides.load_frame(NAME) is None
    (d / "happy.json").write_text(json.dumps({"name": "sad", "rle": [0, 30000]}))
    assert overrides.load_rle(NAME) is None  # fel namn i filen
    (d / "happy.json").write_text(json.dumps({"name": NAME, "rle": [0, 29999]}))
    assert overrides.load_rle(NAME) is None
    for bad in ("", "00\n0000\n", "ff\n", "\n"):  # tom, olika radlängd, byte > 215
        (d / "happy.frame").write_text(bad)
        assert overrides.load_frame(NAME) is None


# --- terminalbilden --------------------------------------------------------------------------------

def test_ansi_uses_override_and_falls_back(dagag_env):
    before = ansi.render(NAME)
    assert before == ansi.render(NAME)
    overrides.save(NAME, edited_rle(5))
    after_rle = edited_rle(5)
    px = build.expand_rle(after_rle)
    assert px[0] == 5
    # bilden är förrenderad från den ändrade pixeldatan, och andra poser påverkas inte
    assert ansi.cells(NAME) != ansi.cells("sad")
    frame_cells = [[(ansi.frames_data.GLYPHS[b // 36], ansi.frames_data.PALETTE[(b // 6) % 6],
                     ansi.frames_data.PALETTE[b % 6]) for b in r] for r in build.build_from_rle(after_rle)]
    assert ansi.cells(NAME) == frame_cells
    # efter reset: originalet igen
    overrides.reset(NAME)
    assert ansi.render(NAME) == before


def test_ansi_override_is_visible_in_render(dagag_env):
    px = [0] * 30000
    for y in range(20, 120):  # ett vitt block, så att bilden skiljer sig tydligt
        for x in range(50, 150):
            px[y * 200 + x] = 5
    overrides.save("sad", rle_of(px))
    out = ansi.render("sad")
    assert "\x1b[38;2;184;255;192m" in out and out != ansi.render("happy")


def test_ansi_silently_falls_back_on_broken_override(dagag_env):
    d = dagag_env.data / "poses"
    d.mkdir()
    (d / "happy.frame").write_text("not hex at all\n")
    assert ansi.cells(NAME) == ansi.cells(NAME)
    assert ansi.render(NAME) == ansi.render("happy")
    ref = [[(ansi.frames_data.GLYPHS[b // 36], ansi.frames_data.PALETTE[(b // 6) % 6],
             ansi.frames_data.PALETTE[b % 6]) for b in r] for r in ansi._frames()[NAME]]
    assert ansi.cells(NAME) == ref


def test_ansi_survives_unreadable_data_dir(monkeypatch):
    monkeypatch.setenv("DAGAG_DATA_DIR", "/nonexistent/dagag-x")
    assert ansi.render(NAME)  # inget undantag


def test_unknown_pose_still_gives_content_even_with_override(dagag_env):
    overrides.save("content", edited_rle())
    assert ansi.cells("finns-inte") == ansi.cells("content")


# --- PNG -------------------------------------------------------------------------------------------

def test_png_encoder_roundtrip():
    pal = overrides.palette()
    px = [i % 6 for i in range(12)]
    w, h, rgba = decode_png(png.encode_indexed(4, 3, px, pal))
    assert (w, h) == (4, 3)
    for i, v in enumerate(px):
        assert rgba[i * 4:i * 4 + 4] == (bytes((0, 0, 0, 0)) if v == 0 else bytes((*pal[v], 255)))


def test_png_encoder_refuses_wrong_sizes():
    with pytest.raises(ValueError):
        png.encode_indexed(2, 2, [0, 0, 0], overrides.palette())
    with pytest.raises(ValueError):
        png.encode_rgba(0, 1, b"")


def test_override_png(dagag_env):
    assert overrides.png(NAME) is None
    rle = edited_rle(5)
    overrides.save(NAME, rle)
    w, h, rgba = decode_png(overrides.png(NAME))
    assert (w, h) == (200, 150) and len(rgba) == 200 * 150 * 4
    pal = overrides.palette()
    for i, v in enumerate(build.expand_rle(rle)):
        assert rgba[i * 4:i * 4 + 4] == (bytes((0, 0, 0, 0)) if v == 0 else bytes((*pal[v], 255)))
