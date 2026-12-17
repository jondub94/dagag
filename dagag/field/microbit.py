"""Valfri micro:bit v2 över USB-seriell (protokollet står överst i tools/microbit/dagag_microbit.py).

Pin skickar rader: `S:<läge>[:orsak]`, `IP:<adress>`, `T:<text>`, `PING`. micro:biten svarar med `HELLO DAGAG-MB 1`,
`BTN:A`, `BTN:B`, `BTN:AB` och `PONG`. Allt som skickas är ASCII utan radbrytning inuti.

Enheten hittas som `SERIAL_BY_ID/*micro*bit*` (ARM mbed DAPLink, USB 0d28:0204), annars `TTY_DIR/ttyACM*`. Den öppnas med
`os.open` och raw-läge 115200, icke-blockerande. Saknas den (eller dras ur) försöker `poll()` igen med några sekunders
mellanrum, utan krasch och utan loggspam: bara byten av tillstånd (ansluten/borta) loggas.
`poll()` ska anropas ofta (watchern gör det var 100:e ms); den väntar aldrig.
"""

from __future__ import annotations

import errno
import fnmatch
import logging
import os
import re
import termios
import time
import tty
import unicodedata
from typing import Callable

from dagag import paths

log = logging.getLogger("dagag.field")

BAUD = termios.B115200
RETRY_S = 3.0  # väntan mellan anslutningsförsök
HEARTBEAT_S = 5.0  # micro:biten faller tillbaka till vilo-animation efter 30 s tystnad
MAX_OUT = 2048  # större kö än så kastas (en död enhet ska inte växa minnet)
MAX_LINE = 200

# LED-/watcherläge -> micro:bit-läge. Läget failed bär dessutom rotorsaken (S:failed:DHCP).
MB_STATE = {
    "no_link": "nolink",
    "link": "link",
    "running": "running",
    "ok": "ok",
    "degraded": "degraded",
    "failed": "failed",
    "exporting": "export",
    "export_done": "exportdone",
    "export_failed": "exportfail",
    "pc_waiting": "pcwait",
    "game": "game",
    "gym": "gym",
    "music": "music",
}
_RESULT_STATES = ("ok", "degraded", "failed")
# Rotorsak (testnamn) -> kort ord som micro:biten rullar. Okända namn visas versalt som de är.
_REASON_WORD = {"dns_config": "DNS", "dns_lookup": "DNS", "external_tcp": "INTERNET", "external_icmp": "INTERNET",
                "gateway_ping": "GATEWAY"}


def ascii_text(text: object, limit: int = 40) -> str:
    """Bara skrivbar ASCII: å/ä/ö blir a/a/o, annat utanför ASCII tas bort, radbrytningar blir mellanslag."""
    s = unicodedata.normalize("NFKD", str(text if text is not None else ""))
    s = s.encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", s).strip()
    return s[:limit]


def short_reason(reason: object) -> str:
    """Rotorsak som kort versal ASCII: `dns_lookup` -> `DNS_LOOKUP`. Tom sträng om inget återstår."""
    s = ascii_text(reason, 24)
    s = _REASON_WORD.get(s.lower(), s).upper()
    return re.sub(r"[^A-Z0-9_]", "", s)[:16]


def state_line(mode: str, reason: object = None) -> str | None:
    """`S:`-raden för ett läge, eller None för okänt läge."""
    word = MB_STATE.get(mode)
    if word is None:
        return None
    why = short_reason(reason) if reason and mode == "failed" else ""
    return f"S:{word}:{why}" if why else f"S:{word}"


def find_device() -> str | None:
    """Sökväg till micro:biten, eller None."""
    by_id = paths.SERIAL_BY_ID
    try:
        names = sorted(os.listdir(by_id))
    except OSError:
        names = []
    for name in names:
        if fnmatch.fnmatch(name.lower(), "*micro*bit*"):
            return str(by_id / name)
    try:
        tty_names = sorted(n for n in os.listdir(paths.TTY_DIR) if fnmatch.fnmatch(n, "ttyACM*"))
    except OSError:
        tty_names = []
    return str(paths.TTY_DIR / tty_names[0]) if tty_names else None


def open_port(path: str) -> int:
    """Öppnar och sätter raw 115200 8N1 utan flödeskontroll. Kastar OSError/termios.error."""
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        tty.setraw(fd)
        attrs = termios.tcgetattr(fd)
        attrs[2] |= termios.CLOCAL | termios.CREAD
        attrs[4] = attrs[5] = BAUD
        attrs[6][termios.VMIN] = 1  # med O_NONBLOCK ger det EAGAIN när inget finns och 0/EIO när enheten är borta
        attrs[6][termios.VTIME] = 0
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
        termios.tcflush(fd, termios.TCIOFLUSH)
    except BaseException:
        os.close(fd)
        raise
    return fd


class MicrobitLink:
    """Håller tillstånd (läge, IP) och sköter anslutningen. Allt anropas från en enda tråd (watcherns huvudloop)."""

    def __init__(self, *, clock: Callable[[], float] = time.monotonic,
                 find: Callable[[], str | None] = find_device,
                 opener: Callable[[str], int] = open_port,
                 on_button: Callable[[str], None] | None = None,
                 retry_s: float = RETRY_S, heartbeat_s: float = HEARTBEAT_S):
        self._clock, self._find, self._open = clock, find, opener
        self._on_button = on_button
        self._retry_s, self._heartbeat_s = retry_s, heartbeat_s
        self._fd: int | None = None
        self._path: str | None = None
        self._next_try = 0.0
        self._next_heartbeat = 0.0
        self._buf = b""
        self._out = b""
        self._state: str | None = None  # färdig S:-rad
        self._ip: str | None = None
        self._last_result: str | None = None
        self._reported_down = False

    # --- tillstånd ---------------------------------------------------------------

    @property
    def connected(self) -> bool:
        return self._fd is not None

    @property
    def state_line(self) -> str | None:
        return self._state

    def set_button_handler(self, handler: Callable[[str], None]) -> None:
        self._on_button = handler

    def set_state(self, mode: str, reason: object = None) -> None:
        """Sätter läget; skickas direkt om det ändrats. Okänt läge ignoreras."""
        line = state_line(mode, reason)
        if line is None:
            return
        if mode in _RESULT_STATES:
            self._last_result = line
        if line != self._state:
            self._state = line
            self._queue(line)
            self._next_heartbeat = self._clock() + self._heartbeat_s

    def set_ip(self, ip: str | None) -> None:
        clean = ascii_text(ip, 45) if ip else None
        if clean and clean != self._ip:
            self._ip = clean
            self._queue(f"IP:{clean}")
        elif not clean and self._ip is not None:
            # adressen försvann (kabeln ur): töm den på micro:biten så B visar "ingen IP"
            self._ip = None
            self._queue("IP:")

    def send_text(self, text: str) -> None:
        t = ascii_text(text)
        if t:
            self._queue(f"T:{t}")

    def send_note(self, hz: int) -> None:
        """M.E.E.P.: spela en ton (hz), 0 = tyst. micro:biten spelar bara i musikläget (S:music)."""
        if isinstance(hz, bool) or not isinstance(hz, int) or hz < 0:
            return
        self._queue(f"N:{min(hz, 20000)}")

    def resend_last_result(self) -> None:
        if self._last_result:
            self._queue(self._last_result)

    # --- anslutning och I/O ------------------------------------------------------

    def _queue(self, line: str) -> None:
        if self._fd is None:
            return
        if len(self._out) + len(line) + 1 <= MAX_OUT:
            self._out += line.encode("ascii", "ignore") + b"\n"
        self._flush()

    def _send_all_state(self) -> None:
        if self._state:
            self._queue(self._state)
        if self._ip:
            self._queue(f"IP:{self._ip}")

    def _connect(self) -> None:
        path = self._find()
        if path is None:
            if not self._reported_down:
                self._reported_down = True
                log.info("ingen micro:bit hittades (försöker igen var %.0f:e sekund)", self._retry_s)
            return
        try:
            self._fd = self._open(path)
        except (OSError, termios.error) as exc:
            if not self._reported_down:
                self._reported_down = True
                log.info("kan inte öppna micro:bit på %s: %s", path, exc)
            return
        self._path, self._buf, self._out = path, b"", b""
        self._reported_down = False
        log.info("micro:bit ansluten på %s", path)
        self._queue("PING")
        self._send_all_state()
        self._next_heartbeat = self._clock() + self._heartbeat_s

    def _drop(self, why: str) -> None:
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            log.info("micro:bit på %s borta (%s)", self._path, why)
        self._fd, self._buf, self._out = None, b"", b""
        self._reported_down = True  # redan loggat; tyst tills den kommer tillbaka
        self._next_try = self._clock() + self._retry_s

    def close(self) -> None:
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
        self._fd = None

    def _flush(self) -> None:
        while self._out and self._fd is not None:
            try:
                n = os.write(self._fd, self._out)
            except BlockingIOError:
                return
            except OSError as exc:
                if exc.errno == errno.EINTR:
                    continue
                self._drop(exc.strerror or "skrivfel")
                return
            self._out = self._out[n:]

    def poll(self) -> None:
        """Ansluter vid behov, läser inkommande rader, skickar kö och pulsslag. Väntar aldrig."""
        now = self._clock()
        if self._fd is None:
            if now >= self._next_try:
                self._next_try = now + self._retry_s
                self._connect()
            return
        if self._path and not os.path.exists(self._path):
            self._drop("enheten försvann")
            return
        self._read()
        if self._fd is None:
            return
        if now >= self._next_heartbeat:
            self._next_heartbeat = now + self._heartbeat_s
            self._send_all_state()
        self._flush()

    def _read(self) -> None:
        while self._fd is not None:
            try:
                data = os.read(self._fd, 256)
            except BlockingIOError:
                return
            except OSError as exc:
                if exc.errno == errno.EINTR:
                    continue
                self._drop(exc.strerror or "läsfel")
                return
            if not data:  # hangup
                self._drop("anslutningen stängdes")
                return
            self._buf += data
            while b"\n" in self._buf:
                raw, self._buf = self._buf.split(b"\n", 1)
                self._handle(raw.decode("ascii", "ignore").strip())
            if len(self._buf) > MAX_LINE:
                self._buf = b""

    def _handle(self, line: str) -> None:
        if line.startswith("HELLO DAGAG-MB"):
            self._send_all_state()
        elif line == "BTN:A":
            if self._on_button:
                self._on_button("A")
        elif line == "BTN:AB":
            self.resend_last_result()
        # BTN:B: micro:biten visar IP själv. PONG och annat ignoreras.
