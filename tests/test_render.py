"""Rapporter: TXT mot golden file (CONTRACT.md 11.1), CSV (11.2), JSON och CLI-raderna (7.6)."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from dagag.diagnostics import runner
from dagag.reports import render
from tests.fakes import failed, fx, ok, ping_result

GOLDEN = Path(__file__).resolve().parent / "golden"
PING_GATEWAY_12 = """PING 172.29.41.16 (172.29.41.16) 56(84) bytes of data.
64 bytes from 172.29.41.16: icmp_seq=1 ttl=64 time=1.2 ms

--- 172.29.41.16 ping statistics ---
4 packets transmitted, 4 received, 0% packet loss, time 603ms
rtt min/avg/max/mdev = 1.100/1.200/1.300/0.058 ms
"""


def spec_example(world, clock, run_id=123, neighbor=True):
    """Exakt scenariot i kontraktets exempel: DNS timeout trots att TCP ut fungerar."""
    from dagag import config
    from dagag.core.safe_exec import ExecResult

    world.dig = lambda: failed(9, stdout=fx("real/lease/dig_timeout.out"), argv=("dig",))
    if neighbor:
        world.lldp = lambda: ok(fx("synthetic_lldp_1.json"))
    world.pings["1.1.1.1"] = lambda: ping_result("real/lease/ping_noreply.out")
    world.pings["172.29.41.16"] = lambda: ExecResult(True, 0, PING_GATEWAY_12, "", None, 1, ("ping",))
    result = runner.run(None, clock, clock.sleep, settings=config.defaults())
    # fasta värden så att filen blir deterministisk
    result.update(run_id=run_id, started_at="2026-11-19T14:32:11+01:00", clock_synced=False, tool_version="0.1.0")
    result["host"]["name"] = "dagag"
    return result


def test_txt_matches_golden_file(world, clock):
    result = spec_example(world, clock)
    assert render.render_txt(result) == (GOLDEN / "report_dns_fail.txt").read_text(encoding="utf-8")


def test_cli_output_matches_spec_example(world, clock):
    result = spec_example(world, clock)
    assert render.render_cli(result) + "\n" == (GOLDEN / "cli_dns_fail.txt").read_text(encoding="utf-8")


def test_txt_omits_clock_note_when_synced(world, clock):
    result = spec_example(world, clock)
    result["clock_synced"] = True
    assert "(klocka ej synkad)" not in render.render_txt(result)
    assert "Tid:            2026-11-19 14:32:11\n" in render.render_txt(result)


def test_txt_unknown_values_and_no_lldp(world, clock):
    world.no_dhcp_apipa()
    world.nm = lambda: failed(1)
    result = spec_example(world, clock)
    text = render.render_txt(result)
    assert "DHCP-server:  (okänt)" in text and "Gateway:      (okänt)" in text and "DNS:          (okänt)" in text
    assert "(ingen LLDP/CDP mottagen)" not in text  # lldp_1 ger en switch
    world.lldp = lambda: ok(fx("synthetic_lldp_0.json"))
    text = render.render_txt(spec_example(world, clock, neighbor=False))
    assert "SWITCHPORT\n----------\n(ingen LLDP/CDP mottagen)\n" in text


def test_txt_with_unsaved_run_shows_unknown_id(world, clock):
    result = spec_example(world, clock, run_id=None)
    assert "Körning:        (okänt)\n" in render.render_txt(result)


def test_txt_ok_run_has_no_actions_line(world, clock):
    from dagag import config

    result = runner.run(None, clock, clock.sleep, settings=config.defaults())
    result["run_id"] = 1
    assert "(inga åtgärder behövs)" in render.render_txt(result)


def test_csv_has_one_row_per_test_with_header(world, clock):
    result = spec_example(world, clock)
    rows = list(csv.reader(io.StringIO(render.render_csv(result))))
    assert rows[0] == ["run_id", "timestamp", "type", "target", "test", "status", "reason", "detail", "duration_ms"]
    assert len(rows) == 1 + 9
    dns = next(r for r in rows if r[4] == "dns_lookup")
    assert dns[0] == "123" and dns[2] == "network" and dns[5] == "FAIL" and dns[6] == "timeout"
    assert dns[7] == "timeout efter 3000 ms"


def test_csv_neutralizes_formulas(world, clock):
    result = spec_example(world, clock)
    result["tests"][0]["detail"] = '=HYPERLINK("http://evil","x")'
    result["tests"][1]["detail"] = "+1+1"
    result["tests"][2]["detail"] = "@SUM(A1)"
    result["tests"][3]["detail"] = "-2+3"
    rows = list(csv.reader(io.StringIO(render.render_csv(result))))
    assert [rows[i][7] for i in (1, 2, 3, 4)] == ["'=HYPERLINK(\"http://evil\",\"x\")", "'+1+1", "'@SUM(A1)", "'-2+3"]


def test_csv_strips_control_characters(world, clock):
    result = spec_example(world, clock)
    result["tests"][0]["detail"] = "a\x1b[31mb\r\nc"
    out = render.render_csv(result)
    assert "\x1b" not in out
    assert len(list(csv.reader(io.StringIO(out)))) == 10


def test_json_roundtrips(world, clock):
    result = spec_example(world, clock)
    assert json.loads(render.render_json(result)) == result


def test_report_basename():
    assert render.report_basename(123, "2026-11-19T14:32:11+01:00") == "run-000123-20261119-143211"


def test_hostile_values_are_cleaned_in_txt(world, clock):
    result = spec_example(world, clock)
    result["switch"]["name"] = "sw\x1b]0;pwned\x07" + "x" * 400
    result["tests"][0]["detail"] = "\x1b[2Jboom"
    text = render.render_txt(result)
    assert "\x1b" not in text and "\x07" not in text
    assert max(len(line) for line in text.splitlines()) < 400
