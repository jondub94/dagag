"""Alla sökvägar på ett ställe (CONTRACT.md 5.3).

Varje sökväg kan överstyras med miljövariabeln DAGAG_<NAMN>. Värdena läses vid
varje åtkomst, så att tester kan sätta miljön efter import:

    from dagag import paths
    paths.DATA_DIR  # Path('/var/lib/dagag') eller $DAGAG_DATA_DIR
"""

from __future__ import annotations

import os
from pathlib import Path

_DEFAULTS: dict[str, str] = {
    "DATA_DIR": "/var/lib/dagag",
    "RUN_DIR": "/run/dagag",
    "ETC_DIR": "/etc/dagag",
    "SYSFS_NET_ROOT": "/sys/class/net",
    "LEDS_ROOT": "/sys/class/leds",
    "RESOLV_CONF": "/etc/resolv.conf",
    "TIMESYNC_FLAG": "/run/systemd/timesync/synchronized",
    "BOOT_ID": "/proc/sys/kernel/random/boot_id",
    "PROC_MOUNTS": "/proc/mounts",
    "DUBAR_DIR": "/opt/dagag/dubar",
    "SERIAL_BY_ID": "/dev/serial/by-id",  # fältläget: micro:bit hittas här
    "TTY_DIR": "/dev",  # fältläget: reserv är ttyACM*
}

NAMES = tuple(_DEFAULTS)


def get(name: str) -> Path:
    if name not in _DEFAULTS:
        raise KeyError(name)
    return Path(os.environ.get(f"DAGAG_{name}", _DEFAULTS[name]))


def db_file() -> Path:
    return get("DATA_DIR") / "dagag.db"


def reports_dir() -> Path:
    return get("DATA_DIR") / "reports"


def state_dir() -> Path:
    return get("DATA_DIR") / "state"


def last_run_file() -> Path:
    return state_dir() / "last_run.json"


def __getattr__(name: str) -> Path:  # modul-nivå: paths.DATA_DIR osv.
    if name in _DEFAULTS:
        return get(name)
    raise AttributeError(name)
