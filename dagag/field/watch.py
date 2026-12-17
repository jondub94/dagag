"""Fältlägets watcher (CONTRACT.md sektion 9 och 10).

Huvudloopen tickar var 100:e ms och gör, i ordning: läs carrier (1/s), läs override-filen, ta emot resultat från
diagnosen, starta en diagnos om det är dags, visa läget på LED och micro:bit, och låt micro:biten läsa/skriva.
Själva diagnosen körs i en bakgrundstråd (den tar upp till en minut), så loopen märker att kabeln dras ur direkt.

Lägen (`phase`):
  nolink   ingen carrier
  pending  carrier finns, väntar på debounce (10 s sedan föregående länk-upp) eller på att låset ska bli ledigt
  link     carrier finns men eth0 har bara en 169.254-adress: direktkabel till en dator (datorläget), ingen körning
  running  diagnos pågår
  result   resultat visas (efter test 1-8, uppdateras när test 9 är klart och körningen sparad)

Allt utifrån (klocka, sömn, carrier, adresser, själva diagnosen, trådstart) går att byta ut i tester.
"""

from __future__ import annotations

import logging
import signal
import threading
import time
from typing import Callable

from dagag.core import safe_exec, sysfs
from dagag.core.lock import LockBusy
from dagag.diagnostics import runner, summary
from dagag.field import led as led_mod
from dagag.field import override
from dagag.field import microbit as mb_mod
from dagag.parsers import ip as ip_parser

log = logging.getLogger("dagag.field")

DEBOUNCE_S = 10.0  # CONTRACT 9 punkt 7
TICK_S = 0.1
CARRIER_POLL_S = 1.0  # CONTRACT 9 punkt 2
ADDRESS_POLL_S = 5.0  # hur ofta adresserna läses (länk-lokal-kontroll, IP till micro:biten)
LOCK_RETRY_S = 5.0
_PROVISIONAL_AFTER = runner.SEQUENCE[-2][0]  # test 8: efter den sätts LED, test 9 (switch_port) fortsätter
_LED_FOR_OVERALL = {"OK": "ok", "DEGRADED": "degraded", "FAILED": "failed"}


def default_addresses(interface: str) -> dict:
    res = safe_exec.ip_addr(interface)
    if not res.ok:
        return {"ipv4": [], "has_lease": False, "link_local_only": False}
    return ip_parser.parse_addr(res.stdout)


def default_run_diagnosis(link_up: float | None, trigger: str,
                          on_progress: Callable[[str, list[dict]], None], *,
                          clock: Callable[[], float] = time.monotonic,
                          sleep: Callable[[float], None] = time.sleep) -> dict:
    """Samma väg som `dagag diagnose network` (`diagnostics.session`), med trigger 'field'. Kastar LockBusy.
    Knapptryckningen loggas i audit_log (action 'button') med körningens id."""
    from dagag.core import db
    from dagag.diagnostics import session

    conn = db.connect()
    try:
        db.init(conn)
        settings = db.all_settings(conn)
        result, save_error = session.run_and_save(conn, settings, trigger="field", source="field",
                                                  link_up=link_up, on_progress=on_progress,
                                                  clock=clock, sleep=sleep)
        if save_error:
            log.warning("kunde inte spara körningen: %s", save_error)
        if trigger == "button":
            try:
                db.audit(conn, "field", "button", {"trigger": "button"}, run_id=result.get("run_id"))
            except Exception as exc:
                log.warning("kunde inte logga knapptryckningen: %s", exc)
        return result
    finally:
        conn.close()


def _thread_spawn(fn: Callable[[], None]) -> None:
    threading.Thread(target=fn, name="dagag-diagnose", daemon=True).start()


class FieldWatcher:
    def __init__(self, *, interface: str = "eth0", led=None, microbit=None, notes=None,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep,
                 carrier: Callable[[], bool | None] | None = None,
                 addresses: Callable[[str], dict] = default_addresses,
                 run_diagnosis: Callable[..., dict] = default_run_diagnosis,
                 spawn: Callable[[Callable[[], None]], None] = _thread_spawn,
                 debounce_s: float = DEBOUNCE_S, tick_s: float = TICK_S,
                 carrier_poll_s: float = CARRIER_POLL_S, address_poll_s: float = ADDRESS_POLL_S,
                 lock_retry_s: float = LOCK_RETRY_S):
        self.interface = interface
        self.led, self.microbit = led, microbit
        self.notes = notes  # tonkanalen från M.E.E.P. (dagag/field/notes.py), eller None
        self._clock, self._sleep = clock, sleep
        self._carrier_fn = carrier or (lambda: sysfs.link_info(interface)["carrier"])
        self._addresses, self._run_diagnosis, self._spawn = addresses, run_diagnosis, spawn
        self._debounce_s, self._tick_s = debounce_s, tick_s
        self._carrier_poll_s, self._address_poll_s, self._lock_retry_s = carrier_poll_s, address_poll_s, lock_retry_s

        self.phase = "nolink"
        self.carrier: bool | None = None
        self.result: tuple[str, str | None] | None = None  # (LED-läge, rotorsak)
        self.override: dict | None = None
        self._last_rise: float | None = None
        self._link_up: float | None = None
        self._start_at = 0.0
        self._next_carrier = 0.0
        self._next_address = 0.0
        self._next_ip = 0.0
        self._gen = 0  # ökas vid varje carrier-ändring: gamla körningar får inte ändra visningen
        self._busy = False  # en diagnostråd lever
        self._lock = threading.Lock()
        self._provisional: tuple[int, tuple[str, str | None]] | None = None
        self._outcome: tuple[int, str, object] | None = None  # (gen, "done"|"busy"|"error", värde)
        self._shown: tuple[str, str | None] | None = None
        self.shown_history: list[tuple[str, str | None]] = []  # för tester och felsökning
        self._restore: tuple[str, tuple[str, str | None] | None] | None = None  # visning före en knappkörning
        if microbit is not None:
            microbit.set_button_handler(self.on_button)

    # --- carrier och debounce ----------------------------------------------------

    def _poll_carrier(self, now: float) -> None:
        if now < self._next_carrier:
            return
        self._next_carrier = now + self._carrier_poll_s
        try:
            up = bool(self._carrier_fn())
        except Exception:  # sysfs får aldrig fälla loopen
            up = False
        was = self.carrier
        self.carrier = up
        if up and not was:
            self._on_rise(now)
        elif not up and was is not False:
            self._on_drop()

    def _on_rise(self, now: float) -> None:
        prev, self._last_rise = self._last_rise, now
        self._link_up = now
        self._gen += 1
        self.result = None
        self._provisional = None
        self._start_at = now
        if prev is not None and now - prev < self._debounce_s:
            self._start_at = prev + self._debounce_s  # CONTRACT 9 punkt 7: skjut upp
        self._next_address = 0.0
        self.phase = "pending"

    def _on_drop(self) -> None:
        self._gen += 1
        self.phase = "nolink"
        self.result = None
        self._provisional = None
        self._remove_persistent_override()

    # --- override-filen ----------------------------------------------------------

    def _remove_persistent_override(self) -> None:
        """Datorlägets override (until_monotonic null) gäller tills kabeln dras (CONTRACT 10)."""
        ov = override.read()
        if ov is not None and ov["until"] is None:
            override.remove()
        if self.override is not None and self.override["until"] is None:
            self.override = None

    def _poll_override(self, now: float) -> None:
        ov = override.read()
        if ov is not None and ov["until"] is not None and now >= ov["until"]:
            override.remove()  # tiden är ute: visa, sedan ta bort filen
            ov = None
        self.override = ov

    # --- diagnosen ---------------------------------------------------------------

    def _link_local_only(self) -> bool:
        try:
            return bool(self._addresses(self.interface).get("link_local_only"))
        except Exception:
            return False

    def _maybe_start(self, now: float) -> None:
        if self._busy or not self.carrier:
            return
        if self.phase == "pending":
            if now < self._start_at:
                return
            if self._link_local_only():  # direktkabel till en dator: ingen körning (CONTRACT 12b.2)
                self.phase = "link"
                self._next_address = now + self._address_poll_s
                return
            self._start_run(now, "field", self._link_up)
        elif self.phase == "link" and now >= self._next_address:
            self._next_address = now + self._address_poll_s
            if not self._link_local_only():  # DHCP-adress har kommit, eller adresserna är borta
                self._start_run(now, "field", self._link_up)

    def _start_run(self, now: float, trigger: str, link_up: float | None) -> None:
        self._busy = True
        self.phase = "running"
        self.result = None
        gen = self._gen

        def progress(name: str, done: list[dict]) -> None:
            if name == _PROVISIONAL_AFTER:  # test 1-8 klara: LED sätts nu, test 9 pågår vidare
                summ = summary.summarize(done, interface=self.interface)
                with self._lock:
                    self._provisional = (gen, (_LED_FOR_OVERALL[summ["overall"]], summ["root_cause"]))

        def work() -> None:
            try:
                outcome = ("done", self._run_diagnosis(link_up, trigger, progress))
            except LockBusy:
                outcome = ("busy", trigger)
            except Exception as exc:
                log.exception("diagnosen i fältläget misslyckades")
                outcome = ("error", exc)
            with self._lock:
                self._outcome = (gen, *outcome)

        self._spawn(work)

    def _take_outcome(self, now: float) -> None:
        with self._lock:
            outcome, self._outcome = self._outcome, None
            prov, self._provisional = self._provisional, None
        if prov is not None and prov[0] == self._gen and self.phase in ("running", "result"):
            self.result, self.phase = prov[1], "result"
        if outcome is None:
            return
        gen, kind, value = outcome
        self._busy = False
        if gen != self._gen or not self.carrier:
            return  # kabeln drogs under körningen: den sparades men LED förblir no_link (CONTRACT 9 punkt 6)
        if kind == "done":
            summ = value["summary"]
            self.result = (_LED_FOR_OVERALL.get(summ["overall"], "failed"), summ["root_cause"])
            self.phase = "result"
        elif kind == "busy" and value == "button":  # låset är taget: knappen gör ingenting, visa det som var
            log.info("knapp A: diagnos pågår redan (låset är taget)")
            self.phase, self.result = self._restore or ("link", None)
        elif kind == "busy":  # CLI (eller något annat) håller diagnose.lock: försök igen strax
            log.info("diagnos pågår redan (låset är taget); försöker igen om %.0f s", self._lock_retry_s)
            self.phase, self._start_at = "pending", now + self._lock_retry_s
        else:
            self.result, self.phase = ("failed", "ERROR"), "result"

    # --- knapp A -----------------------------------------------------------------

    def on_button(self, button: str) -> None:
        """BTN:A från micro:biten: ny diagnos, men bara med carrier och utan pågående diagnos."""
        if button != "A" or not self.carrier or self._busy:
            return
        log.info("knapp A: ny diagnos")
        self._restore = (self.phase, self.result)
        self._start_run(self._clock(), "button", None)

    # --- visning -----------------------------------------------------------------

    def display(self) -> tuple[str, str | None]:
        """(läge, orsak) som LED och micro:bit ska visa just nu."""
        if self.override is not None:
            return self.override["mode"], None
        if self.phase == "nolink":
            return "no_link", None
        if self.phase in ("pending", "link"):
            return "link", None
        if self.phase == "result" and self.result is not None:
            return self.result
        return "running", None

    def _render(self, now: float) -> None:
        shown = self.display()
        if shown != self._shown:
            self._shown = shown
            self.shown_history.append(shown)
            if self.led is not None:
                self.led.set_mode(shown[0])
            if self.microbit is not None:
                self.microbit.set_state(*shown)
        if self.microbit is not None and now >= self._next_ip:
            self._next_ip = now + self._address_poll_s
            if self.carrier and self.microbit.connected:
                self.microbit.set_ip(self._current_ip())

    def _current_ip(self) -> str | None:
        """Routbar IPv4 om det finns, annars 169.254-adressen."""
        try:
            addrs = self._addresses(self.interface).get("ipv4") or []
        except Exception:
            return None
        routable = [a["address"] for a in addrs if not a.get("link_local")]
        if routable:
            return routable[0]
        return addrs[0]["address"] if addrs else None

    # --- loopen ------------------------------------------------------------------

    def step(self) -> None:
        now = self._clock()
        self._poll_carrier(now)
        self._poll_override(now)
        self._take_outcome(now)
        self._maybe_start(now)
        self._render(now)
        self._forward_notes()
        if self.microbit is not None:
            self.microbit.poll()

    def _forward_notes(self) -> None:
        """M.E.E.P.: toner går till micro:biten bara medan den är i musikläget. Annars kastas de."""
        if self.notes is None:
            return
        tones = self.notes.drain()
        if not tones or self.microbit is None or self._shown is None or self._shown[0] != "music":
            return
        for hz in tones:
            self.microbit.send_note(hz)

    def run(self, stop: Callable[[], bool]) -> None:
        """Kör tills `stop()` är sann. Återställer LED-triggern och stänger micro:biten vid avslut."""
        if self.led is not None:
            self.led.open()
            self.led.set_mode("running")  # CONTRACT 9 punkt 1
            self.led.start()
        if self.notes is not None:
            self.notes.open()
        try:
            while not stop():
                self.step()
                if self.notes is not None and self.notes.is_open:
                    self.notes.wait(self._tick_s)  # vaknar direkt när en ton kommer
                else:
                    self._sleep(self._tick_s)
        finally:
            if self.notes is not None:
                self.notes.close()
            if self.microbit is not None:
                self.microbit.close()
            if self.led is not None:
                self.led.close()


def _interface_from_settings() -> str:
    from dagag.core import db

    conn = None
    try:
        conn = db.connect()
        db.init(conn)
        return db.get_setting(conn, "interface")
    except Exception:
        return "eth0"
    finally:
        if conn is not None:
            conn.close()


def main() -> int:
    """`dagag field watch`. Avslutar rent vid SIGTERM/SIGINT."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    stop = threading.Event()

    def on_signal(signum, _frame):
        stop.set()

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)
    from dagag.field import notes as notes_mod

    watcher = FieldWatcher(interface=_interface_from_settings(), led=led_mod.ActLed(), microbit=mb_mod.MicrobitLink(),
                           notes=notes_mod.NoteInbox())
    log.info("fältläget startar på %s", watcher.interface)
    watcher.run(stop.is_set)
    return 0
