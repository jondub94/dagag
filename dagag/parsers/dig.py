"""Parser för `dig +time= +tries= name A` (standardutskrift)."""

from __future__ import annotations

import ipaddress
import re

from dagag.sanitize import clean

_STATUS = re.compile(r"status: ([A-Z]+)")
_QTIME = re.compile(r";; Query time: (\d+) msec")
_SERVER = re.compile(r";; SERVER: ([0-9.]+)#(\d+)")
_TIMEOUT = ("connection timed out", "no servers could be reached", "communications error")


def parse(stdout: str) -> dict:
    """{'ok', 'status', 'timeout', 'answers', 'query_time_ms', 'server'}

    status: NOERROR, NXDOMAIN, SERVFAIL, REFUSED ... eller None (inget svar alls).
    answers: lista med IPv4-adresser ur ANSWER SECTION (A-poster).
    """
    text = stdout or ""
    out = {"ok": False, "status": None, "timeout": False, "answers": [], "query_time_ms": None, "server": None}
    low = text.lower()
    if any(t in low for t in _TIMEOUT) and "status:" not in text:
        out["timeout"] = True
        return out
    m = _STATUS.search(text)
    if m:
        out["status"] = clean(m.group(1), 16)
        out["ok"] = True
    q = _QTIME.search(text)
    if q:
        out["query_time_ms"] = int(q.group(1))
    s = _SERVER.search(text)
    if s:
        try:
            out["server"] = str(ipaddress.ip_address(s.group(1)))
        except ValueError:
            pass
    in_answer = False
    for line in text.splitlines():
        if line.startswith(";; ANSWER SECTION"):
            in_answer = True
            continue
        if in_answer:
            if not line.strip() or line.startswith(";;"):
                in_answer = False
                continue
            parts = line.split()
            if len(parts) >= 5 and parts[2] == "IN" and parts[3] == "A":
                try:
                    out["answers"].append(str(ipaddress.ip_address(parts[4])))
                except ValueError:
                    pass
    return out
