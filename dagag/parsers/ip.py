"""Parsers för `ip -j addr show dev X` och `ip -j route show` (rena funktioner)."""

from __future__ import annotations

import ipaddress
import json

from dagag.sanitize import clean

LINK_LOCAL = ipaddress.ip_network("169.254.0.0/16")


def _load(text: str):
    try:
        return json.loads(text or "[]")
    except json.JSONDecodeError:
        return None


def parse_addr(text: str) -> dict:
    """Returnerar {'ok', 'ifname', 'operstate', 'mac', 'ipv4': [...], 'has_lease', 'link_local_only'}.

    ipv4-poster: {'address', 'prefixlen', 'link_local', 'dynamic'}.
    """
    data = _load(text)
    result = {"ok": False, "ifname": None, "operstate": None, "mac": None, "ipv4": [],
              "has_lease": False, "link_local_only": False}
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        return result
    entry = data[0]
    result["ok"] = True
    result["ifname"] = clean(entry.get("ifname"), 15) or None
    result["operstate"] = clean(entry.get("operstate"), 16) or None
    result["mac"] = clean(entry.get("address"), 17).lower() or None
    for info in entry.get("addr_info") or []:
        if not isinstance(info, dict) or info.get("family") != "inet":
            continue
        try:
            addr = ipaddress.ip_address(str(info.get("local")))
            plen = int(info.get("prefixlen"))
        except (ValueError, TypeError):
            continue
        if addr.version != 4 or not 0 <= plen <= 32:
            continue
        result["ipv4"].append({
            "address": str(addr),
            "prefixlen": plen,
            "link_local": addr in LINK_LOCAL,
            "dynamic": bool(info.get("dynamic")),
        })
    routable = [a for a in result["ipv4"] if not a["link_local"]]
    result["has_lease"] = bool(routable)
    result["link_local_only"] = bool(result["ipv4"]) and not routable
    return result


def parse_routes(text: str, interface: str | None = None) -> dict:
    """Default-routes sorterade på metric (lägst först), filtrerade på interface om angivet.

    Returnerar {'ok', 'default': {...} | None, 'others': [...]}; post = {'gateway','dev','metric','protocol'}.
    """
    data = _load(text)
    if not isinstance(data, list):
        return {"ok": False, "default": None, "others": []}
    defaults = []
    for r in data:
        if not isinstance(r, dict) or r.get("dst") != "default":
            continue
        try:
            gw = str(ipaddress.ip_address(str(r.get("gateway"))))
        except ValueError:
            continue
        dev = clean(r.get("dev"), 15)
        if interface and dev != interface:
            continue
        try:
            metric = int(r.get("metric", 0))
        except (TypeError, ValueError):
            metric = 0
        defaults.append({"gateway": gw, "dev": dev, "metric": metric, "protocol": clean(r.get("protocol"), 16) or None})
    defaults.sort(key=lambda d: d["metric"])
    return {"ok": True, "default": defaults[0] if defaults else None, "others": defaults[1:]}
