"""Telefonlägets tillstånd: telefonlistan, ett pågående kollande (ett i taget) och ihopparning.

Inget här känner till Flask eller databasen: `save` (spara körningen) och `notify` (LED/micro:bit) skickas in av appen.
Telefonernas serienummer och udid lämnar aldrig det här objektet: API:t ser bara ett löpnummer ("phone 1") och
tillståndet. udid lagras i minnet (`_udids`) bara så länge listan gäller, för anropet `idevicepair pair`.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import threading
import time
from pathlib import Path
from typing import Callable

from dagag import paths
from dagag.phone import tools
from dagag.pc import store, validate

MAX_RESULTS_BYTES = 2 * 1024 * 1024
LIST_CACHE_S = 1.0  # flera flikar som pollar ska inte starta en adb var
KINDS = ("android", "ios")


class Busy(Exception):
    """En telefonkoll (eller ihopparning) pågår redan."""


class Unavailable(Exception):
    """Kollen kan inte startas (skriptet eller schemat saknas). str(exc) säger vad som saknas."""


class BadIndex(ValueError):
    pass


class PhoneService:
    def __init__(self, *, dubar_dir: Callable[[], Path], save: Callable[[dict, str, str | None], int],
                 notify: Callable[[str], None], notify_result: Callable[[str], None],
                 clock: Callable[[], float] = time.monotonic,
                 clock_synced: Callable[[], bool] = lambda: paths.TIMESYNC_FLAG.exists(),
                 spawn: Callable[[Callable[[], None]], None] | None = None):
        self._dubar_dir, self._save, self._notify, self._notify_result = dubar_dir, save, notify, notify_result
        self._clock, self._clock_synced = clock, clock_synced
        self._spawn = spawn or (lambda fn: threading.Thread(target=fn, name="dagag-phone", daemon=True).start())
        self._lock = threading.Lock()  # hålls under hela kollen och under ihopparning: bara en åt gången
        self._list_lock = threading.Lock()
        self._cache: tuple[float, list[dict]] | None = None
        self._udids: list[str | None] = []
        self._running = False
        self._last: dict | None = None  # {run_id, client_ip, error}

    # --- telefonlistan -----------------------------------------------------------------------------------

    def devices(self, fresh: bool = False) -> list[dict]:
        """[{kind, state}] i ordningen Android först, sedan iPhone. Löpnumret är platsen i listan + 1."""
        with self._list_lock:
            now = self._clock()
            if not fresh and self._cache and 0 <= now - self._cache[0] < LIST_CACHE_S:
                return [dict(d) for d in self._cache[1]]
            listed: list[dict] = []
            udids: list[str | None] = []
            for state in tools.list_android():
                listed.append({"kind": "android", "state": state})
                udids.append(None)
            for udid in tools.list_ios():
                listed.append({"kind": "ios", "state": "ready" if tools.validate_ios(udid) else "not_paired"})
                udids.append(udid)
            self._cache, self._udids = (now, listed), udids
            return [dict(d) for d in listed]

    def status(self, client_ip: str) -> dict:
        found = tools.detect_tools()
        body: dict = {"tools": found, "missing_packages": tools.missing_packages(found),
                      "script": tools.script_path(self._dubar_dir()).is_file(), "running": self._running}
        devices: list[dict] = []
        if not self._running:  # under en kollning rörs inte adb (samma server, samma telefon)
            devices = [{"index": i + 1, "name": f"phone {i + 1}", **d} for i, d in enumerate(self.devices())]
        body["devices"] = devices
        last = self._last
        if last and last["client_ip"] == client_ip and not self._running:
            if last.get("run_id") is not None:
                body["run_id"] = last["run_id"]
            if last.get("error"):
                body["error"] = last["error"]
        return body

    # --- ihopparning (bara efter ett klick) -------------------------------------------------------------

    def pair(self, index: object) -> dict:
        """Parar ihop iPhone nummer `index`. Kastar BadIndex (inte en iPhone / finns inte / redan ihopparad) eller Busy."""
        if type(index) is not int or index < 1:
            raise BadIndex("index måste vara ett positivt heltal")
        if not self._lock.acquire(blocking=False):
            raise Busy()
        try:
            listed = self.devices(fresh=True)
            if index > len(listed):
                raise BadIndex("ingen sådan telefon")
            dev, udid = listed[index - 1], self._udids[index - 1]
            if dev["kind"] != "ios" or udid is None:
                raise BadIndex("bara en iPhone kan paras ihop")
            if dev["state"] != "not_paired":
                raise BadIndex("den här telefonen är redan ihopparad")
            ok = tools.pair_ios(udid)
            state = "ready" if ok and tools.validate_ios(udid) else "not_paired"
            self._cache = None
            return {"paired": state == "ready", "state": state}
        finally:
            self._lock.release()

    # --- kollen ----------------------------------------------------------------------------------------

    def start_check(self, lang: str, anonymize: bool, client_ip: str, box_ip: str | None = None) -> None:
        """Startar kollen i en tråd. Kastar Busy eller Unavailable. Resultatet syns i `status`."""
        if not tools.script_path(self._dubar_dir()).is_file():
            raise Unavailable("D.U.B.A.R.:s telefonkoll saknas på lådan (phone/dubar-phone.sh)")
        try:
            schema = validate.load_schema(self._dubar_dir())
        except validate.SchemaMissing as exc:
            raise Unavailable(str(exc)) from exc
        if not self._lock.acquire(blocking=False):
            raise Busy()
        self._running, self._last, self._cache = True, None, None
        try:
            self._notify("phone_running")
            self._spawn(lambda: self._work(lang, anonymize, client_ip, box_ip, schema))
        except BaseException:
            self._running = False
            self._lock.release()
            raise

    def _work(self, lang: str, anonymize: bool, client_ip: str, box_ip: str | None, schema: dict) -> None:
        last: dict = {"run_id": None, "client_ip": client_ip, "error": "failed"}
        overall = ""
        out_dir: Path | None = None
        try:
            base = paths.DATA_DIR / "tmp"
            base.mkdir(mode=0o700, parents=True, exist_ok=True)
            out_dir = Path(tempfile.mkdtemp(prefix="phone-", dir=base))
            res = tools.run_script(self._dubar_dir(), out_dir, lang, anonymize, not self._clock_synced())
            if res.error == "timeout":
                last["error"] = "timeout"
            elif res.error:
                last["error"] = "failed"
            elif res.returncode == 4:
                last["error"] = "no_phone"  # ingen körning sparas: "ingen telefon" är inget resultat om en telefon
            elif res.returncode in (0, 1, 2):
                results = self._read_results(out_dir, schema)
                if results is None:
                    last["error"] = "bad_results"
                else:
                    last.update(run_id=self._save(results, client_ip, box_ip), error=None)
                    overall = results.get("overall", "")
        except Exception:
            last["error"] = "failed"  # inget undantag får lämna tråden; detaljer finns inte att logga utan att riskera ID:n
        finally:
            if out_dir is not None:
                shutil.rmtree(out_dir, ignore_errors=True)
            self._last, self._running = last, False
            self._lock.release()
        try:
            if last["error"] is None:
                self._notify_result(store.map_overall(overall))
            else:
                self._notify("phone_idle")
        except Exception:
            pass

    @staticmethod
    def _read_results(out_dir: Path, schema: dict) -> dict | None:
        files = [p for p in out_dir.glob("*/results.json") if p.is_file() and not p.is_symlink()]
        if len(files) != 1 or files[0].stat().st_size > MAX_RESULTS_BYTES:
            return None
        try:
            data = json.loads(files[0].read_text(encoding="utf-8"))
            results = validate.validate_and_sanitize(data, schema)
        except (OSError, ValueError):  # ValidationError är en ValueError
            return None
        if results.get("platform") not in KINDS:
            return None
        return results
