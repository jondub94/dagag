"""Drivrutin för ACT-lampan (CONTRACT.md sektion 10).

Watchern äger lampan ensam. Blink görs i mjukvara: en tick-tråd (50 ms) växlar `brightness`. Läget `running` använder
i stället kärntriggern `heartbeat`. Saknas lampan eller skrivrätten loggas en varning en gång och allt går vidare
utan LED.

`tick()` kan anropas direkt (tester gör det med en fejkad klocka); tråden anropar den bara var 50:e ms.
"""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Callable

from dagag.core import sysfs

log = logging.getLogger("dagag.field")

TICK_S = 0.05

# Läge -> (nivå, millisekunder)-segment som upprepas. Nivå 1 = tänd.
PATTERNS: dict[str, tuple[tuple[int, int], ...]] = {
    "no_link": ((1, 50), (0, 2950)),                 # 50 ms puls var 3:e s
    "link": ((1, 50), (0, 950)),                     # kabel finns men inget test pågår: 50 ms puls varje sekund
    "ok": ((1, 1000),),                              # fast sken
    "degraded": ((1, 1000), (0, 1000)),              # 1 s på / 1 s av
    "failed": ((1, 100), (0, 100)),                  # 100 ms på / 100 ms av
    "exporting": ((1, 900), (0, 100)),               # 900 ms på / 100 ms av
    "pc_waiting": ((1, 100), (0, 100), (1, 100), (0, 700)),  # två korta blink, sedan 700 ms av
    "game": ((1, 50), (0, 450)),                     # någon spelar Mycel på Pin: snabb puls
    "gym": ((1, 300), (0, 300)),                     # ett G.Y.M.-pass pågår: takt som ett jämnt tempo
    "music": ((1, 150), (0, 150), (1, 150), (0, 550)),  # M.E.E.P. spelar på micro:biten: en liten rytm
}
# Lägen som visas en stund och sedan går tillbaka till föregående läge: (mönster, sekunder).
TRANSIENT: dict[str, tuple[str, float]] = {
    "export_done": ("ok", 3.0),
    "export_failed": ("failed", 5.0),
}
RUNNING = "running"  # kärntrigger heartbeat
MODES = frozenset(PATTERNS) | frozenset(TRANSIENT) | {RUNNING}
# Lägen som inte ersätter "föregående läge" (det som visas när en tillfällig visning är slut).
_OVERLAY = frozenset({"exporting"}) | frozenset(TRANSIENT)


class ActLed:
    def __init__(self, *, clock: Callable[[], float] = time.monotonic, tick_s: float = TICK_S):
        self._clock = clock
        self._tick_s = tick_s
        self._lock = threading.Lock()
        self._led: Path | None = None
        self._saved_trigger: str | None = None
        self._max = "1"
        self._base = "no_link"
        self._shown = "no_link"  # det läge som visas (kan vara ett tillfälligt)
        self._shown_until: float | None = None
        self._since = clock()
        self._trigger: str | None = None  # senast skrivna trigger
        self._level: int | None = None  # senast skrivna nivå
        self._disabled = False
        self._warned = False
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    # --- livscykel ---------------------------------------------------------------

    @property
    def available(self) -> bool:
        return self._led is not None and not self._disabled

    @property
    def mode(self) -> str:
        """Läget som visas just nu (ett tillfälligt läge räknas, så länge det visas)."""
        with self._lock:
            return self._effective(self._clock())[0]

    def open(self) -> bool:
        """Hittar lampan och sparar dess trigger. Returnerar False (och varnar en gång) om lampan saknas."""
        led = sysfs.find_led()
        if led is None:
            self._warn("ingen ACT-lampa hittades; fortsätter utan LED")
            return False
        self._led = led
        self._saved_trigger = sysfs.read_trigger(led)
        try:
            self._max = (led / "max_brightness").read_text(encoding="ascii").strip() or "1"
            if not self._max.isdigit() or int(self._max) < 1:
                self._max = "1"
        except OSError:
            self._max = "1"
        return True

    def start(self) -> None:
        """Startar tick-tråden. Anropa `open()` först."""
        if self._thread is not None:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="dagag-led", daemon=True)
        self._thread.start()

    def close(self) -> None:
        """Stoppar tråden och återställer den sparade triggern."""
        self._stop.set()
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.join(timeout=1.0)
        with self._lock:
            if self._led is not None and self._saved_trigger and not self._disabled:
                sysfs.write_led(self._led, "trigger", self._saved_trigger)
            self._trigger = None
            self._level = None
            self._led = None

    def _loop(self) -> None:
        while not self._stop.wait(self._tick_s):
            self.tick()

    def _warn(self, text: str) -> None:
        if not self._warned:
            self._warned = True
            log.warning(text)

    # --- lägen -------------------------------------------------------------------

    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            raise ValueError(f"okänt LED-läge: {mode!r}")
        with self._lock:
            now = self._clock()
            if mode in TRANSIENT:
                pattern, seconds = TRANSIENT[mode]
                self._shown, self._shown_until = pattern, now + seconds
            else:
                self._shown, self._shown_until = mode, None
                if mode not in _OVERLAY:
                    self._base = mode
            self._since = now
        self.tick()

    def _effective(self, now: float) -> tuple[str, float]:
        """(läge, tidpunkt då det började visas). Går tillbaka till `_base` när ett tillfälligt läge tagit slut."""
        if self._shown_until is not None and now >= self._shown_until:
            self._shown, self._shown_until, self._since = self._base, None, self._shown_until
        return self._shown, self._since

    @staticmethod
    def level_at(mode: str, elapsed_s: float) -> int:
        """Nivå (0/1) för ett mjukvarumönster `elapsed_s` sekunder efter att läget började."""
        segments = PATTERNS[mode]
        total = sum(ms for _, ms in segments)
        pos = (max(0.0, elapsed_s) * 1000.0) % total
        for level, ms in segments:
            if pos < ms:
                return level
            pos -= ms
        return segments[-1][0]

    def tick(self) -> None:
        with self._lock:
            led = self._led
            if led is None or self._disabled:
                return
            now = self._clock()
            mode, since = self._effective(now)
            if mode == RUNNING:
                self._write("trigger", "heartbeat")
                self._level = None
                return
            self._write("trigger", "none")
            level = self.level_at(mode, now - since)
            if level != self._level:
                if self._write("brightness", self._max if level else "0"):
                    self._level = level

    def _write(self, attr: str, value: str) -> bool:
        """Skriver bara när värdet ändrats (trigger) eller anroparen vet att nivån ändrats. Varnar en gång vid fel."""
        if attr == "trigger":
            if self._trigger == value:
                return True
            ok = sysfs.write_led(self._led, "trigger", value)
            if ok:
                self._trigger = value
                self._level = None  # ny trigger: brightness är okänd
        else:
            ok = sysfs.write_led(self._led, "brightness", value)
        if not ok:
            self._disabled = True
            self._warn(f"kan inte skriva {attr} på {self._led}; fortsätter utan LED (saknas skrivrätt? se deploy/99-dagag-led.rules)")
        return ok
