"""Rapporter och CLI-text: TXT (11.1), CSV (11.2), JSON och radformatet i 7.6.

Alla funktioner är rena: resultat-dict in, text ut. Strängar som kan komma från nätet saneras
igen här (de är redan sanerade i parsers), och CSV-celler får formelskydd.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime

from dagag.sanitize import clean, csv_cell

UNKNOWN = "(okänt)"
NO_LLDP = "(ingen LLDP/CDP mottagen)"
NO_ACTIONS = "(inga åtgärder behövs)"
HEADER_WIDTH = 16

CSV_COLUMNS = ("run_id", "timestamp", "type", "target", "test", "status", "reason", "detail", "duration_ms")


def _s(value, default: str = UNKNOWN) -> str:
    text = clean(value, 256)
    return text if text else default


def report_stamp(started_at: str) -> str:
    """YYYYMMDD-HHMMSS ur ett ISO-datum (lokal tid som den sparades)."""
    return datetime.fromisoformat(started_at).strftime("%Y%m%d-%H%M%S")


def report_basename(run_id: int, started_at: str) -> str:
    return f"run-{run_id:06d}-{report_stamp(started_at)}"


def format_test_line(test: dict) -> str:
    """`[PASS] Länk: eth0 uppe, 100 Mbps full duplex`"""
    return f"[{test['status']}] {_s(test['label'])}: {_s(test['detail'], '')}".rstrip()


def render_json(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2) + "\n"


def render_csv(result: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    run_id = result.get("run_id")
    for t in result["tests"]:
        writer.writerow([
            "" if run_id is None else run_id,
            csv_cell(result.get("started_at")),
            csv_cell(result.get("type")),
            csv_cell(result.get("target")),
            csv_cell(t["name"]),
            csv_cell(t["status"]),
            csv_cell(t.get("reason")),
            csv_cell(t.get("detail")),
            t.get("duration_ms", 0),
        ])
    return buf.getvalue()


def _header(result: dict) -> list[str]:
    started = result.get("started_at")
    when = datetime.fromisoformat(started).strftime("%Y-%m-%d %H:%M:%S") if started else UNKNOWN
    if not result.get("clock_synced"):
        when += " (klocka ej synkad)"
    run_id = result.get("run_id")
    host = result.get("host") or {}
    host_line = f"{_s(host.get('name'))} ({_s(host.get('ip'))}, MAC {_s(host.get('mac'))})"
    rows = [
        ("Körning:", UNKNOWN if run_id is None else f"#{run_id:06d}"),
        ("Tid:", when),
        ("Verktyg:", f"Diagnostic And General Administration Grid (D.A.G.A.G.) v{_s(result.get('tool_version'))}"),
        ("Host:", host_line),
        ("Interface:", _s(result.get("interface"))),
        ("Diagnostyp:", _s(result.get("type"))),
        ("Övergripande:", _s((result.get("summary") or {}).get("overall"))),
    ]
    return ["D.A.G.A.G. DIAGNOSRAPPORT", "=" * 25] + [f"{k:<{HEADER_WIDTH}}{v}" for k, v in rows]


def _section(title: str, body: list[str]) -> list[str]:
    return ["", title, "-" * len(title)] + body


def render_txt(result: dict) -> str:
    """Rapporten enligt mallen i CONTRACT.md 11.1."""
    summ = result["summary"]
    net = result.get("network") or {}
    sw = result.get("switch") or {}

    lines = _header(result)
    lines += _section("TESTER", [format_test_line(t) for t in result["tests"]])
    dns = net.get("dns") or []
    lines += _section("NÄTVERK", [
        f"DHCP-server:  {_s(net.get('dhcp_server'))}",
        f"Gateway:      {_s(net.get('gateway'))}",
        f"DNS:          {', '.join(_s(d) for d in dns) if dns else UNKNOWN}",
    ])
    if sw.get("name") or sw.get("port") or sw.get("vlan"):
        switch_body = [f"Switch:  {_s(sw.get('name'))}", f"Port:    {_s(sw.get('port'))}", f"VLAN:    {_s(sw.get('vlan'))}"]
    else:
        switch_body = [NO_LLDP]
    lines += _section("SWITCHPORT", switch_body)
    lines += _section("SLUTSATS", [_s(summ.get("conclusion"))])
    actions = summ.get("recommended_actions") or []
    lines += _section("REKOMMENDERADE ÅTGÄRDER",
                      [f"{i}. {_s(a)}" for i, a in enumerate(actions, 1)] if actions else [NO_ACTIONS])
    lines += _section("TEKNIKERANTECKNINGAR", ["(fylls i manuellt)"])
    return "\n".join(lines) + "\n"


def render_cli(result: dict) -> str:
    """Utskriften i 7.6: en rad per test, sedan SLUTSATS och ÅTGÄRD."""
    summ = result["summary"]
    lines = [format_test_line(t) for t in result["tests"]]
    lines += ["", f"SLUTSATS: {_s(summ.get('conclusion'))}"]
    actions = summ.get("recommended_actions") or []
    if actions:
        lines.append("ÅTGÄRD:")
        lines += [f"  - {_s(a)}" for a in actions]
    return "\n".join(lines)
