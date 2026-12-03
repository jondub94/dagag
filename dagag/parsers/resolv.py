"""Parser för /etc/resolv.conf."""

from __future__ import annotations

import ipaddress

from dagag.sanitize import clean


def parse(text: str) -> dict:
    """{'nameservers': [ip, ...], 'search': [domän, ...]} – bara giltiga IPv4/IPv6-adresser."""
    servers, search = [], []
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].split(";", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if parts[0] == "nameserver" and len(parts) >= 2:
            try:
                servers.append(str(ipaddress.ip_address(parts[1].split("%", 1)[0])))
            except ValueError:
                continue
        elif parts[0] in ("search", "domain"):
            search.extend(clean(p, 128) for p in parts[1:7] if clean(p, 128))
    return {"nameservers": servers[:3], "search": search[:6]}
