"""Lås så att två diagnoser aldrig körs samtidigt (CONTRACT.md sektion 9)."""

from __future__ import annotations

import contextlib
import fcntl
import os
from typing import Iterator

from dagag import paths


class LockBusy(RuntimeError):
    """En annan diagnos pågår. CLI svarar med exitkod 3."""


def _open_lock_file() -> int:
    """Öppnar låsfilen i RUN_DIR. Går inte det (före steg 3 finns inget /run/dagag som `dagag` får skriva i)
    används DATA_DIR/state i stället. Låset hålls bara medan processen lever, så en kvarglömd fil gör inget."""
    try:
        paths.RUN_DIR.mkdir(parents=True, exist_ok=True)
        return os.open(paths.RUN_DIR / "diagnose.lock", os.O_RDWR | os.O_CREAT, 0o600)
    except OSError:
        paths.state_dir().mkdir(parents=True, exist_ok=True, mode=0o700)
        return os.open(paths.state_dir() / "diagnose.lock", os.O_RDWR | os.O_CREAT, 0o600)


@contextlib.contextmanager
def diagnose_lock() -> Iterator[None]:
    fd = _open_lock_file()
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise LockBusy("diagnos pågår") from exc
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)
