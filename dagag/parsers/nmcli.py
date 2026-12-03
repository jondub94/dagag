"""Parser för `nmcli -t -f DHCP4 device show <iface>` (terse-läge).

Rader ser ut som `DHCP4.OPTION[3]:dhcp_server_identifier = 192.168.1.1`.
I terse-läge escapas kolon i värden som `\\:`.
"""

from __future__ import annotations

import ipaddress
import re

from dagag.sanitize import clean

_OPT = re.compile(r"^([a-z0-9_]+) = (.*)$")


def _split_terse(line: str) -> tuple[str, str] | None:
    i = 0
    while i < len(line):
        if line[i] == "\\":
            i += 2
            continue
        if line[i] == ":":
            return line[:i], line[i + 1:].replace("\\:", ":").replace("\\\\", "\\")
        i += 1
    return None


def parse_dhcp4(text: str) -> dict:
    """{'ok', 'dhcp_server', 'lease_time_s', 'options': {namn: värde}}"""
    options: dict[str, str] = {}
    for raw in (text or "").splitlines():
        kv = _split_terse(raw.strip())
        if not kv or not kv[0].startswith("DHCP4.OPTION"):
            continue
        m = _OPT.match(kv[1].strip())
        if m:
            options[m.group(1)] = clean(m.group(2).strip(), 128)
    server = None
    if "dhcp_server_identifier" in options:
        try:
            server = str(ipaddress.ip_address(options["dhcp_server_identifier"]))
        except ValueError:
            server = None
    lease = options.get("dhcp_lease_time")
    lease_s = int(lease) if lease and lease.isdigit() else None
    return {"ok": bool(options), "dhcp_server": server, "lease_time_s": lease_s,
            "options": {k: v for k, v in options.items() if k in ("dhcp_server_identifier", "dhcp_lease_time", "routers", "domain_name_servers", "ip_address", "subnet_mask")}}
