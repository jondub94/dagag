"""Maskoten (CONTRACT.md 13): 48 poser, mappningstabellen och ANSI-kantarellen."""

from __future__ import annotations

import io
import re

import pytest

from dagag.mascot import ansi, poses

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def test_there_are_48_unique_pose_names_in_contract_order():
    assert len(poses.POSE_NAMES) == 48 and len(set(poses.POSE_NAMES)) == 48
    assert poses.POSE_NAMES[0] == "happy" and poses.POSE_NAMES[29] == "relieved"
    assert poses.POSE_NAMES[38] == "confused" and poses.POSE_NAMES[39] == "confident"
    assert poses.POSE_NAMES[45] == "thoughtful" and poses.POSE_NAMES[47] == "distrustful"
    assert poses.POSE_NAMES.index("furious-2") == 10 and poses.POSE_NAMES.index("pout-2") == 24


@pytest.mark.parametrize("situation,pose", [
    ("ok", "happy"), ("degraded", "uncomfortable"), ("failed", "distressed"), ("running", "thoughtful"),
    ("no_run", "thoughtful"), ("no_link", "confused"), ("status", "content"), ("login", "content"),
    ("help", "confident"), ("action", "confident"), ("pc_menu", "confident"), ("pc_waiting", "thoughtful"),
    ("dubar_ok", "happy"), ("dubar_warning", "uncomfortable"), ("dubar_error", "distressed"),
    ("purge_done", "relieved"),
])
def test_mapping_table(situation, pose):
    assert poses.pose_for(situation) == pose


def test_every_mapped_pose_exists():
    assert set(poses.SITUATION_POSE.values()) <= set(poses.POSE_NAMES)


def test_unknown_situation_falls_back_to_content():
    assert poses.pose_for("något-nytt") == "content"


@pytest.mark.parametrize("overall,root,pose", [
    ("OK", None, "happy"), ("DEGRADED", None, "uncomfortable"), ("FAILED", "dhcp", "distressed"),
    ("FAILED", "link", "confused"),
])
def test_pose_for_overall(overall, root, pose):
    assert poses.pose_for_overall(overall, root) == pose


ALLOWED = set(" ▀▄▌▐█")


def test_every_pose_has_a_frame_with_only_safe_glyphs():
    for pose in poses.POSE_NAMES:
        cols, rows = ansi.size(pose)
        assert 40 <= cols <= 72 and 20 <= rows <= 36, pose
        plain = ANSI_RE.sub("", ansi.render(pose))
        assert set(plain) <= ALLOWED | {"\n"}, pose
        assert all(len(r) <= cols for r in plain.splitlines())


def test_poses_the_table_uses_look_different():
    used = sorted(set(poses.SITUATION_POSE.values()))
    assert len({ansi.render(p) for p in used}) == len(used)


def test_unknown_pose_falls_back_to_content():
    assert ansi.render("finns-inte") == ansi.render("content")


class Stream(io.StringIO):
    def __init__(self, tty):
        super().__init__()
        self._tty = tty

    def isatty(self):
        return self._tty


def test_show_only_on_tty():
    tty, pipe = Stream(True), Stream(False)
    assert ansi.show(tty, "happy", environ={"COLUMNS": "120"}) is True and "\x1b[38;2;" in tty.getvalue()
    assert ansi.show(pipe, "happy", environ={"COLUMNS": "120"}) is False and pipe.getvalue() == ""


def test_show_respects_flags_and_env():
    for kwargs in ({"no_mascot": True}, {"as_json": True}, {"environ": {"DAGAG_NO_MASCOT": "1"}}):
        s = Stream(True)
        kwargs.setdefault("environ", {})
        assert ansi.show(s, "happy", **kwargs) is False and s.getvalue() == ""


def test_no_color_hides_the_mascot():
    s = Stream(True)
    assert ansi.show(s, "happy", environ={"NO_COLOR": "1", "COLUMNS": "120"}) is False
    assert s.getvalue() == ""


def test_narrow_terminal_hides_the_mascot():
    s = Stream(True)
    assert ansi.show(s, "happy", environ={"COLUMNS": "40"}) is False and s.getvalue() == ""


def test_stream_without_isatty_is_treated_as_not_a_tty():
    class Bare:
        def write(self, s):
            pass

    assert ansi.should_show(Bare(), environ={}) is False
