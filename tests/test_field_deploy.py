"""Kontroll av fältlägets deploy-filer (CONTRACT.md 9, 10)."""

from __future__ import annotations

import re
from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def _active(name: str) -> str:
    return "\n".join(ln.strip() for ln in (DEPLOY / name).read_text().splitlines()
                     if ln.strip() and not ln.strip().startswith("#"))


def test_field_service_directives():
    text = _active("dagag-field.service")
    for d in ("User=dagag", "SupplementaryGroups=dialout", "RuntimeDirectory=dagag", "RuntimeDirectoryPreserve=yes",
              "Restart=on-failure", "ExecStart=/usr/local/bin/dagag field watch", "NoNewPrivileges=yes",
              "CapabilityBoundingSet=", "ProtectSystem=strict"):
        assert re.search(rf"^{re.escape(d)}$", text, re.M), d


def test_field_service_can_reach_leds_and_tty():
    text = _active("dagag-field.service")
    assert "PrivateDevices" not in text  # skulle gömma /dev/ttyACM*
    assert "ProtectKernelTunables" not in text  # skulle göra /sys skrivskyddat


def test_web_service_shares_run_dir():
    text = _active("dagag-web.service")
    assert re.search(r"^RuntimeDirectory=dagag$", text, re.M)
    assert re.search(r"^RuntimeDirectoryPreserve=yes$", text, re.M)


def test_udev_rule_gives_group_dagag_write_access():
    text = _active("99-dagag-led.rules")
    assert 'SUBSYSTEM=="leds"' in text and 'KERNEL=="ACT|led0"' in text
    assert "chgrp dagag /sys%p/trigger /sys%p/brightness" in text
    assert "chmod g+w /sys%p/trigger /sys%p/brightness" in text


def test_install_md_has_field_section():
    text = (DEPLOY / "INSTALL.md").read_text()
    assert "## Fältläget" in text
    for needle in ("udevadm control --reload", "usermod -aG dialout dagag", "systemctl is-active dagag-field",
                   "journalctl -u dagag-field -n 20", "systemctl disable --now dagag-field"):
        assert needle in text, needle
