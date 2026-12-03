"""Kör en diagnos under `diagnose.lock` och sparar den (CONTRACT.md 9, 14).

Delas av `dagag diagnose network` (CLI) och fältläget, så att båda går samma väg: lås, `safe_exec.collect`,
`runner.run`, `retention.save_run`. Inget här skriver ut något.
"""

from __future__ import annotations

import sqlite3
import time
from typing import Callable

from dagag.core import safe_exec
from dagag.core.lock import diagnose_lock
from dagag.diagnostics import runner
from dagag.reports import retention


def run_and_save(conn, settings: dict, *, trigger: str = "cli", source: str = "cli",
                 link_up: float | None = None,
                 on_progress: Callable[[str, list[dict]], None] | None = None,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> tuple[dict, str | None]:
    """(resultat, sparfel). Kastar `LockBusy` om en annan diagnos pågår. Sparfelet är None när allt sparades."""
    save_error = None
    with diagnose_lock():
        with safe_exec.collect() as calls:
            result = runner.run(link_up, clock, sleep, settings=settings, trigger=trigger, on_progress=on_progress)
        try:
            retention.save_run(conn, result, calls, source=source)
        except (OSError, sqlite3.Error) as exc:
            save_error = str(exc)
    return result, save_error
