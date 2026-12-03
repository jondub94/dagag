import copy
import json
from pathlib import Path

import pytest

from dagag.pc import validate

SCHEMA_DIR = Path(__file__).resolve().parent / "fixtures" / "dubar"


@pytest.fixture
def schema():
    return validate.load_schema(SCHEMA_DIR)


def test_demo_is_valid(schema, pc_demo):
    validate.check(pc_demo, schema)


def err(data, schema):
    with pytest.raises(validate.ValidationError) as exc:
        validate.check(data, schema)
    assert "\n" not in str(exc.value)
    return str(exc.value)


def test_missing_required_key(schema, pc_demo):
    del pc_demo["findings"]
    assert "findings" in err(pc_demo, schema)


def test_tool_must_be_dubar(schema, pc_demo):
    pc_demo["tool"] = "OTHER"
    assert "tool" in err(pc_demo, schema) and "DUBAR" in err(pc_demo, schema)


@pytest.mark.parametrize("path,value,word", [
    (("overall",), "Fine", "overall"),
    (("language",), "de", "language"),
    (("computer",), 5, "computer"),
    (("findings", 0, "status"), "Bad", "findings[0].status"),
    (("findings", 1, "weight"), 11, "weight"),
    (("findings", 1, "weight"), 0, "weight"),
    (("findings", 1, "weight"), True, "weight"),
    (("findings", 1, "weight"), 1.5, "weight"),
    (("findings", 0, "needs_admin"), "no", "needs_admin"),
    (("findings", 0, "title"), "", "title"),
    (("findings",), [], "findings"),
    (("findings",), {}, "findings"),
    (("detected", "identity"), "alien", "identity"),
    (("ladders", 0, "steps", 0, "status"), "maybe", "status"),
    (("symptoms",), [], "symptoms"),
    (("symptoms",), 5, "symptoms"),
    (("facts", "Computer"), 5, "Computer"),
    (("most_likely_cause",), ["a"] * 6, "most_likely_cause"),
    (("not_checked", 0, "reason"), "because", "reason"),
])
def test_bad_values(schema, pc_demo, path, value, word):
    d = copy.deepcopy(pc_demo)
    target = d
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    assert word in err(d, schema)


def test_symptoms_and_tags_accept_string_or_list(schema, pc_demo):
    pc_demo["symptoms"] = "audio network"
    pc_demo["findings"][0]["tags"] = "a b"
    validate.check(pc_demo, schema)
    pc_demo["findings"][0]["tags"] = ["a", 1]
    err(pc_demo, schema)


def test_not_an_object(schema):
    for bad in (None, [], "x", 5):
        err(bad, schema)


def test_optional_fields_checked_when_present(schema, pc_demo):
    pc_demo["run_seconds"] = -1
    assert "run_seconds" in err(pc_demo, schema)
    pc_demo["run_seconds"] = 12.5
    validate.check(pc_demo, schema)


def test_schema_missing(tmp_path):
    with pytest.raises(validate.SchemaMissing):
        validate.load_schema(tmp_path)


# --- sanering ---------------------------------------------------------------------------------

def test_sanitize_strips_control_chars_and_caps_length(pc_demo):
    pc_demo["computer"] = "PC\x1b]0;evil\x07-01" + "x" * 300
    pc_demo["findings"][0]["title"] = "\x1b[31mRött\x1b[0m\u0085titel"
    pc_demo["findings"][0]["text"] = "rad ett\nrad två\x1b[2J\ttab\x00" + "y" * 9000
    pc_demo["findings"][0]["raw"] = "a\r\nb\x7f"
    pc_demo["facts"]["Computer"] = "z" * 1000
    out = validate.sanitize(pc_demo)
    assert "\x1b" not in out["computer"] and len(out["computer"]) == 128
    assert out["findings"][0]["title"] == "[31mRött[0mtitel"
    text = out["findings"][0]["text"]
    assert text.startswith("rad ett\nrad två[2J tab") and "\x1b" not in text and len(text) == 8192
    assert out["findings"][0]["raw"] == "a\nb"
    assert len(out["facts"]["Computer"]) == 512
    blob = json.dumps(out, ensure_ascii=False)
    assert not any(ord(c) < 0x20 and c != "\n" for c in json.loads(blob)["findings"][0]["text"])


def test_sanitize_cleans_keys_and_keeps_other_types(pc_demo):
    out = validate.sanitize({"a\x1bb": 1, "ok": True, "n": None, "list": ["x\x07", 2]})
    assert out == {"ab": 1, "ok": True, "n": None, "list": ["x", 2]}
    clean = validate.sanitize(pc_demo)
    assert clean["findings"][0]["weight"] == pc_demo["findings"][0]["weight"]
    assert clean["overall"] == pc_demo["overall"]


def test_sanitize_keeps_newlines_in_most_likely_cause():
    assert validate.sanitize({"most_likely_cause": ["a\nb" + "c" * 200]})["most_likely_cause"][0].startswith("a\nb")
