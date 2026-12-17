"""Tonkanalen från M.E.E.P. (webben) till Pins micro:bit (fältläget).

Override-filen läses bara en gång per tick (0,1 s), vilket räcker för lägen men är för segt för ett piano.
Tonerna går därför som datagram över en unix-socket i `RUN_DIR` (`/run/dagag`, delad mellan dagag-web och
dagag-field, båda kör som användaren `dagag`). Fältläget väntar på socketen i stället för att sova, så en ton
skickas vidare till micro:biten direkt.

Ett datagram är en ASCII-siffra: tonens frekvens i hertz, 0 = tyst. Allt annat kastas. Fältläget skickar bara
vidare medan micro:biten är i musikläget (override `music`, satt av /meep/active), så tonkanalen kan aldrig
störa ett test, datorläget eller en export.

Importerar inget tungt: webbprocessen använder `send`.
"""

from __future__ import annotations

import errno
import logging
import os
import select
from pathlib import Path

from dagag import paths
from dagag.core import net

log = logging.getLogger("dagag.field")

NAME = "microbit_notes.sock"
MIN_HZ, MAX_HZ = 20, 20000
MAX_PER_DRAIN = 32  # högst så många toner per tick, resten kastas (en sida som spammar ska inte fylla kön)


def path() -> Path:
    return paths.RUN_DIR / NAME


def parse(data: bytes) -> int | None:
    """Frekvensen i ett datagram, eller None om det inte är en giltig ton. 0 = tyst."""
    try:
        text = data.decode("ascii").strip()
    except UnicodeDecodeError:
        return None
    if not text.isdigit() or len(text) > 5:
        return None
    hz = int(text)
    if hz == 0:
        return 0
    return max(MIN_HZ, min(MAX_HZ, hz))


def send(hz: int) -> bool:
    """Webben: skicka en ton till fältläget. Kastar aldrig; False om fältläget inte lyssnar."""
    if isinstance(hz, bool) or not isinstance(hz, int) or hz < 0:
        return False
    return net.unix_dgram_send(str(path()), str(min(hz, MAX_HZ)).encode("ascii"))


class NoteInbox:
    """Fältläget: tar emot toner. `wait(timeout)` ersätter loopens sleep, `drain()` ger tonerna i ordning."""

    def __init__(self, sock_path: Path | None = None):
        self._path = Path(sock_path) if sock_path is not None else path()
        self._sock = None  # socket från net.unix_dgram_bind

    def open(self) -> bool:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            try:
                self._path.unlink()  # gammal socket efter en krasch
            except FileNotFoundError:
                pass
            sock = net.unix_dgram_bind(str(self._path))
            os.chmod(self._path, 0o600)  # bara användaren dagag (webben och fältläget)
            self._sock = sock
            return True
        except OSError as exc:
            log.warning("tonkanalen %s gick inte att öppna: %s (M.E.E.P. spelar inte på micro:biten)",
                        self._path, exc)
            self._sock = None
            return False

    @property
    def is_open(self) -> bool:
        return self._sock is not None

    def wait(self, timeout: float) -> None:
        """Väntar högst `timeout` sekunder, men vaknar direkt när en ton kommer."""
        if self._sock is None:
            return
        try:
            select.select([self._sock], [], [], max(0.0, timeout))
        except (OSError, ValueError) as exc:
            if getattr(exc, "errno", None) != errno.EINTR:
                log.debug("tonkanalen: %s", exc)

    def drain(self) -> list[int]:
        out: list[int] = []
        if self._sock is None:
            return out
        while True:
            try:
                data = self._sock.recv(64)
            except BlockingIOError:
                break
            except OSError:
                break
            hz = parse(data)
            if hz is not None and len(out) < MAX_PER_DRAIN:
                out.append(hz)
        return out

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
            try:
                self._path.unlink()
            except OSError:
                pass


__all__ = ["MAX_HZ", "MIN_HZ", "NoteInbox", "parse", "path", "send"]
