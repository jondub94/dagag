"""Parser för iputils `ping -n` (LC_ALL=C)."""

from __future__ import annotations

import re

_SUMMARY = re.compile(
    r"(\d+) packets transmitted, (\d+) (?:packets )?received(?:, \+(\d+) errors)?(?:, \+\d+ duplicates)?, ([\d.]+)% packet loss"
)
_RTT = re.compile(r"(?:rtt|round-trip) min/avg/max/(?:mdev|stddev) = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms")
_PERM = ("operation not permitted", "permission denied")


def parse(stdout: str, stderr: str = "") -> dict:
    """{'ok', 'transmitted', 'received', 'errors', 'loss_pct', 'rtt_min_ms', 'rtt_avg_ms', 'rtt_max_ms', 'permission_denied', 'unreachable'}"""
    text = stdout or ""
    out = {"ok": False, "transmitted": None, "received": None, "errors": 0, "loss_pct": None,
           "rtt_min_ms": None, "rtt_avg_ms": None, "rtt_max_ms": None,
           "permission_denied": any(m in ((stderr or "") + text).lower() for m in _PERM),
           "unreachable": "network is unreachable" in ((stderr or "") + text).lower()}
    m = _SUMMARY.search(text)
    if m:
        out["ok"] = True
        out["transmitted"] = int(m.group(1))
        out["received"] = int(m.group(2))
        out["errors"] = int(m.group(3) or 0)
        out["loss_pct"] = float(m.group(4))
    r = _RTT.search(text)
    if r:
        out["rtt_min_ms"], out["rtt_avg_ms"], out["rtt_max_ms"] = (float(r.group(i)) for i in (1, 2, 3))
    return out
