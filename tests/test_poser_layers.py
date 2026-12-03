"""Lager i poseditorn: validering, sammanplattning, spara/återställa och /poser/data."""

from __future__ import annotations

import json

import pytest

from dagag.mascot import ansi, build, overrides
from test_poser_overrides import NAME, rle_of
from test_poser_web import H, make_client, save

T = overrides.TRANSPARENT


@pytest.fixture
def poser(tmp_path):
    return make_client(tmp_path)


def base_px():
    return build.expand_rle(overrides.original_rle(NAME))


def two_layers():
    """Bakgrund = originalet, lager 2 = en genomskinlig bild med ett 5x5-block av färg 3 uppe till vänster."""
    top = [T] * 30000
    for y in range(5):
        for x in range(5):
            top[y * 200 + x] = 3
    bottom = base_px()
    layers = [{"name": "Bakgrund", "visible": True, "rle": rle_of(bottom)},
              {"name": "Lager 2", "visible": True, "rle": rle_of(top)}]
    flat = list(bottom)
    for i, v in enumerate(top):
        if v != T:
            flat[i] = v
    return layers, flat


def test_flatten_top_down_hidden_and_transparent():
    layers, flat = two_layers()
    assert overrides.flatten(layers) == flat
    layers[1]["visible"] = False
    assert overrides.flatten(layers) == base_px()
    layers[0]["visible"] = False
    assert overrides.flatten(layers) == [0] * 30000
    only_t = [{"name": "a", "visible": True, "rle": [T, 30000]}]
    assert overrides.flatten(only_t) == [0] * 30000


def test_flatten_upper_layer_wins():
    a = {"name": "a", "visible": True, "rle": [1, 30000]}
    b = {"name": "b", "visible": True, "rle": [2, 100, T, 29900]}
    out = overrides.flatten([a, b])
    assert out[:100] == [2] * 100 and out[100:] == [1] * 29900


@pytest.mark.parametrize("bad", [
    None, [], "x", [{}], [{"name": "a", "rle": [0, 30000]}],
    [{"name": "a", "visible": 1, "rle": [0, 30000]}],
    [{"name": "a", "visible": True, "rle": [6, 30000]}],
    [{"name": "a", "visible": True, "rle": [254, 30000]}],
    [{"name": "a", "visible": True, "rle": [0, 29999]}],
    [{"name": "a", "visible": True, "rle": [0, 30000, 1]}],
    [{"name": "a", "visible": True, "rle": [0, 0, 1, 30000]}],
    [{"name": "a", "visible": True, "rle": [True, 30000]}],
    [{"name": "", "visible": True, "rle": [0, 30000]}],
    [{"name": "   ", "visible": True, "rle": [0, 30000]}],
    [{"name": "x" * 25, "visible": True, "rle": [0, 30000]}],
    [{"name": 5, "visible": True, "rle": [0, 30000]}],
    [{"name": "a", "visible": True, "rle": [0, 30000]}] * 9,
])
def test_validate_layers_rejects(bad):
    with pytest.raises(ValueError):
        overrides.validate_layers(bad)


def test_validate_layers_sanitizes_name():
    ok = overrides.validate_layers([{"name": "  Hå\x00r\n<b>\t ", "visible": False, "rle": [T, 30000]}])
    assert ok[0]["name"] == "Hår<b>" and ok[0]["visible"] is False
    assert len(overrides.validate_layers([{"name": "x" * 24, "visible": True, "rle": [0, 30000]}] * 8)) == 8


def test_save_with_layers_roundtrip(poser):
    layers, flat = two_layers()
    r = save(poser, name=NAME, rle=rle_of(flat), layers=layers)
    assert r.status_code == 200 and r.get_json()["edited"] is True
    assert (overrides.poses_dir() / (NAME + ".layers.json")).is_file()
    assert overrides.load_rle(NAME) == rle_of(flat)
    assert overrides.load_layers(NAME) == layers
    data = poser.get("/poser/data").get_json()
    entry = next(p for p in data["poses"] if p["name"] == NAME)
    assert entry["layers"] == layers and entry["rle"] == rle_of(flat)
    other = next(p for p in data["poses"] if p["name"] != NAME)
    assert "layers" not in other


def test_terminal_shows_flattened_result(poser):
    layers, flat = two_layers()
    assert save(poser, name=NAME, rle=rle_of(flat), layers=layers).status_code == 200
    assert overrides.load_frame(NAME) == build.build_frame(flat)
    layers[1]["visible"] = False
    flat2 = overrides.flatten(layers)
    assert save(poser, name=NAME, rle=rle_of(flat2), layers=layers).status_code == 200
    assert overrides.load_frame(NAME) == build.build_frame(flat2)


def test_mismatch_between_layers_and_rle_is_400(poser):
    layers, flat = two_layers()
    wrong = list(flat)
    wrong[10000] = (wrong[10000] + 1) % 6
    r = save(poser, name=NAME, rle=rle_of(wrong), layers=layers)
    assert r.status_code == 400 and "error" in r.get_json()
    assert not overrides.is_edited(NAME)
    assert not (overrides.poses_dir() / (NAME + ".layers.json")).exists()
    # dolda lager ska inte räknas med
    layers[1]["visible"] = False
    assert save(poser, name=NAME, rle=rle_of(flat), layers=layers).status_code == 400


def test_invalid_layers_is_400_and_writes_nothing(poser):
    layers, flat = two_layers()
    layers[1]["rle"] = [7, 30000]
    assert save(poser, name=NAME, rle=rle_of(flat), layers=layers).status_code == 400
    assert not overrides.is_edited(NAME)


def test_save_without_layers_removes_old_layers(poser):
    layers, flat = two_layers()
    save(poser, name=NAME, rle=rle_of(flat), layers=layers)
    assert save(poser, name=NAME, rle=rle_of(flat)).status_code == 200
    assert overrides.load_layers(NAME) is None
    assert not (overrides.poses_dir() / (NAME + ".layers.json")).exists()
    entry = next(p for p in poser.get("/poser/data").get_json()["poses"] if p["name"] == NAME)
    assert "layers" not in entry


def test_reset_removes_layers(poser):
    layers, flat = two_layers()
    save(poser, name=NAME, rle=rle_of(flat), layers=layers)
    r = save(poser, name=NAME, reset=True)
    assert r.status_code == 200 and r.get_json()["edited"] is False
    assert not list(overrides.poses_dir().glob(NAME + ".*"))


def test_single_layer_identical_to_original_is_reset(poser):
    one = [{"name": "Bakgrund", "visible": True, "rle": overrides.original_rle(NAME)}]
    r = save(poser, name=NAME, rle=overrides.original_rle(NAME), layers=one)
    assert r.get_json()["edited"] is False
    assert not list(overrides.poses_dir().glob(NAME + ".*")) if overrides.poses_dir().exists() else True


def test_stale_layers_file_is_ignored(poser):
    layers, flat = two_layers()
    save(poser, name=NAME, rle=rle_of(flat), layers=layers)
    # bilden ändras utan lager (t.ex. via direkt filändring): lagerfilen stämmer inte längre
    other = list(flat)
    other[20000] = (other[20000] + 1) % 6
    p = overrides.poses_dir() / (NAME + ".json")
    d = json.loads(p.read_text())
    d["rle"] = rle_of(other)
    p.write_text(json.dumps(d))
    assert overrides.load_layers(NAME) is None


def test_corrupt_layers_file_is_ignored(poser):
    layers, flat = two_layers()
    save(poser, name=NAME, rle=rle_of(flat), layers=layers)
    (overrides.poses_dir() / (NAME + ".layers.json")).write_text("{trasig")
    assert overrides.load_layers(NAME) is None
    assert poser.get("/poser/data").status_code == 200


def test_layers_body_larger_than_64kb_accepted(poser):
    # åtta lager med brus: långt över gamla 64 KB-gränsen men under 512 KB
    noisy = [(i // 5 + i // 200) % 6 for i in range(30000)]
    top = [T if i % 5 else noisy[i] for i in range(30000)]
    layers = [{"name": "Bakgrund", "visible": True, "rle": rle_of(noisy)}]
    layers += [{"name": "L%d" % n, "visible": False, "rle": rle_of(top)} for n in range(2, 5)]
    body = json.dumps({"name": NAME, "rle": rle_of(noisy), "layers": layers})
    assert 64 * 1024 < len(body) < 512 * 1024
    assert save(poser, name=NAME, rle=rle_of(noisy), layers=layers).status_code == 200


def test_ansi_render_uses_flattened(poser):
    layers, flat = two_layers()
    save(poser, name=NAME, rle=rle_of(flat), layers=layers)
    assert ansi.render(NAME) != ""
