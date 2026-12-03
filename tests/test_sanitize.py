import pytest

from dagag import sanitize
from dagag.sanitize import clean, clean_long, csv_cell


def has_control(s: str) -> bool:
    return any(ord(c) < 0x20 or 0x7F <= ord(c) <= 0x9F for c in s)


def test_plain_text_unchanged():
    assert clean("sw-kontor-02 åäö") == "sw-kontor-02 åäö"


def test_none_is_empty():
    assert clean(None) == ""


def test_non_string_is_stringified():
    assert clean(42) == "42"


def test_removes_esc_and_csi_bytes():
    assert clean("\x1b[31mröd\x1b[0m") == "[31mröd[0m"
    assert not has_control(clean("\x1b[2Jx"))


def test_removes_osc_sequence_controls():
    out = clean("\x1b]0;pwned\x07titel")
    assert "\x1b" not in out and "\x07" not in out
    assert out == "]0;pwnedtitel"


def test_removes_c1_range():
    assert clean("a\x80b\x9bc\x9fd") == "abcd"
    assert clean("a\xa0b") == "a\xa0b"  # NBSP (0xA0) är inte C1


def test_removes_del_and_nul():
    assert clean("a\x7fb\x00c") == "abc"


def test_removes_newlines_and_tabs_by_default():
    assert clean("a\nb\r\nc\td") == "abcd"


def test_truncates_to_max_len():
    assert clean("x" * 500) == "x" * sanitize.SHORT_MAX
    assert clean("x" * 500, max_len=10) == "x" * 10


def test_truncates_after_removing_controls():
    assert clean("\x1b" * 200 + "abc", max_len=5) == "abc"


def test_keep_newlines():
    assert clean("a\nb\x1b\tc\r", keep_newlines=True) == "a\nb c"


def test_keep_newlines_still_strips_other_controls():
    out = clean("rad1\nrad2\x00\x07\x9b", keep_newlines=True)
    assert out == "rad1\nrad2"


def test_clean_long_limit_and_newlines():
    assert clean_long("a\nb") == "a\nb"
    assert len(clean_long("x" * 20000)) == sanitize.LONG_MAX == 8192
    assert not has_control(clean_long("a\x1b[0m\x00\nb").replace("\n", ""))


@pytest.mark.parametrize("start", ["=", "+", "-", "@", "\t", "\r"])
def test_csv_cell_prefixes_dangerous(start):
    # \t och \r tas bort av clean() först, så prefixet gäller det som blir kvar
    out = csv_cell(f"{start}HYPERLINK(1)")
    if start in "\t\r":
        assert out == "HYPERLINK(1)"
    else:
        assert out == "'" + start + "HYPERLINK(1)"


@pytest.mark.parametrize("value", ["=1+1", "+1", "-1", "@SUM(A1)"])
def test_csv_cell_prefix_exact(value):
    assert csv_cell(value) == "'" + value


def test_csv_cell_leading_tab_or_cr_never_reaches_excel_as_formula():
    # kontrolltecken tas bort, men en formel bakom dem måste fortfarande neutraliseras
    assert csv_cell("\t=1+1") == "'=1+1"
    assert csv_cell("\r@x") == "'@x"


def test_csv_cell_safe_value_untouched():
    assert csv_cell("normal text = ok") == "normal text = ok"
    assert csv_cell("") == ""
    assert csv_cell(None) == ""
    assert csv_cell(12) == "12"


def test_csv_cell_strips_controls():
    assert not has_control(csv_cell("a\x1b[0mb\x00"))
