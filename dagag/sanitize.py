"""Sanering av data som kommer från nätet eller från en annan dator (CONTRACT.md 7.2, 12b.7).

Tar bort C0/C1-kontrolltecken och DEL så att text från t.ex. en switchs LLDP-namn
inte kan styra en terminal (ANSI/OSC-sekvenser) eller gömma sig i rapporter.
"""

from __future__ import annotations

SHORT_MAX = 128
LONG_MAX = 8192

_CSV_DANGEROUS_START = ("=", "+", "-", "@", "\t", "\r")


def _is_control(ch: str) -> bool:
    o = ord(ch)
    return o < 0x20 or o == 0x7F or 0x80 <= o <= 0x9F


def clean(value: object, max_len: int = SHORT_MAX, keep_newlines: bool = False) -> str:
    """Returnerar en säker sträng: inga kontrolltecken, högst max_len tecken.

    keep_newlines=True behåller \\n (och gör \\t till mellanslag) för fritextfält.
    None blir tom sträng.
    """
    if value is None:
        return ""
    text = str(value)
    out = []
    for ch in text:
        if keep_newlines and ch == "\n":
            out.append(ch)
        elif keep_newlines and ch == "\t":
            out.append(" ")
        elif _is_control(ch):
            continue
        else:
            out.append(ch)
    return "".join(out)[:max_len]


def clean_long(value: object) -> str:
    """Fritext (DUBAR-texter, sammanfattningar): radbrytningar kvar, max 8 KB."""
    return clean(value, max_len=LONG_MAX, keep_newlines=True)


def csv_cell(value: object) -> str:
    """Skyddar mot formelinjektion när CSV öppnas i Excel."""
    text = clean(value, max_len=LONG_MAX)
    if text.startswith(_CSV_DANGEROUS_START):
        return "'" + text
    return text
