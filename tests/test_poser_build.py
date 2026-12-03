"""Terminalbilden ur pixeldata (dagag/mascot/build.py) ska bli byte för byte som frames_data."""

from __future__ import annotations

import sys

import pytest

from dagag.mascot import ansi, build, overrides
from dagag.mascot.poses import POSE_NAMES


def test_pose_pixels_cover_all_poses_in_order():
    assert [p["name"] for p in overrides._pixels()["poses"]] == list(POSE_NAMES)


@pytest.mark.parametrize("name", POSE_NAMES)
def test_build_is_byte_identical_to_frames_data(name):
    frame = build.build_from_rle(overrides.original_rle(name))
    assert frame == ansi._frames()[name]


def test_expand_rle_gives_30000_pixels_for_every_pose():
    for name in POSE_NAMES:
        assert len(build.expand_rle(overrides.original_rle(name))) == 30000


def test_build_rejects_wrong_size_and_empty_pose():
    with pytest.raises(ValueError):
        build.build_frame([0] * 10)
    with pytest.raises(ValueError):
        build.build_frame([0] * 30000)  # inget synligt


@pytest.mark.skipif(sys.maxsize <= 2**32, reason="jämför med plattformens egen hash (64 bitar)")
def test_emulated_tuple_hash_matches_cpython():
    for c in build.PALETTE:
        assert build.tuple_hash64(c) == hash(c) & build._M


def test_set_order_matches_a_real_set():
    import itertools

    for q in itertools.product(range(6), repeat=4):
        real = [build.PALETTE.index(c) for c in set(build.PALETTE[i] for i in q)]
        if sys.maxsize > 2**32:
            assert build._set_order(list(q)) == real


def test_packaged_pngs_match_pose_pixels():
    """pose_pixels.json är samma bilder som de medföljande PNG:erna (kräver Pillow, bara i test)."""
    Image = pytest.importorskip("PIL.Image")
    import io

    from dagag.mascot import png

    pal = overrides.palette()
    root = overrides.PIXELS_FILE.parents[1] / "web" / "static" / "pc" / "img"
    for name in POSE_NAMES:
        mine = Image.open(io.BytesIO(png.encode_indexed(200, 150, build.expand_rle(overrides.original_rle(name)), pal)))
        theirs = Image.open(root / f"dagag-{name}.png")
        assert mine.convert("RGBA").tobytes() == theirs.convert("RGBA").tobytes(), name
