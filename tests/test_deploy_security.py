"""Enkel kontroll av deploy/nftables.conf och dagag-web.service (CONTRACT.md 3.2/3.3)."""

from __future__ import annotations

import re
from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def _active(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]


def test_nftables_drop_policy_and_8080_open_for_lan_mode():
    lines = _active((DEPLOY / "nftables.conf").read_text())
    assert any("hook input" in ln and "policy drop" in ln for ln in lines)
    rules_8080 = [ln for ln in lines if "dport 8080" in ln]
    # nätverksläget: appen släpper bara in öppna sidor och inloggade (tests/test_lan_web.py)
    assert rules_8080 == ["tcp dport 8080 accept"]


def test_nftables_allows_contract_ports():
    text = "\n".join(_active((DEPLOY / "nftables.conf").read_text()))
    for needle in ("established,related", 'iif "lo"', "dport 22", "dport 5353", "dport 68"):
        assert needle in text


def test_web_service_hardening_directives():
    text = "\n".join(_active((DEPLOY / "dagag-web.service").read_text()))
    for d in ("ProtectHome=yes", "PrivateDevices=yes", "ProtectKernelTunables=yes",
              "CapabilityBoundingSet=", "SystemCallArchitectures=native",
              "MemoryDenyWriteExecute=yes", "NoNewPrivileges=yes",
              "ReadWritePaths=/var/lib/dagag",
              "RestrictAddressFamilies=AF_INET AF_UNIX AF_NETLINK"):
        assert re.search(rf"^{re.escape(d)}$", text, re.M), d
