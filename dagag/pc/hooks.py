"""Krokar från datorläget till LED och micro:bit (CONTRACT.md 10, 12b).

Webbprocessen äger inte lampan: den skriver `RUN_DIR/led_override.json` med `until_monotonic` = null, och fältläges-
watchern visar läget tills kabeln dras ur (då tar den bort filen). Ett fel här får aldrig stoppa webben.
"""

from __future__ import annotations

from dagag.field import override

_MODE_FOR_OVERALL = {"OK": "ok", "DEGRADED": "degraded", "FAILED": "failed"}


def on_state(state: str) -> None:
    """state: waiting | running | done | expired | phone_running | phone_idle. En token skapad (waiting) eller zipen hämtad (running) -> `pc_waiting`.
    `done` följs av `on_result`; `expired` ändrar inget (lampan visar tills kabeln dras)."""
    if state in ("waiting", "running"):
        override.write("pc_waiting")
    elif state == "phone_running":  # telefonkollen pågår: LED och micro:bit visar "running" (CONTRACT 12c)
        override.write("running")
    elif state == "phone_idle":  # kollen gav inget resultat (ingen telefon, fel): tillbaka till vanligt läge
        override.remove()


def on_result(overall: str) -> None:
    """overall: `OK`, `DEGRADED` eller `FAILED` (efter översättning från D.U.B.A.R.:s Warning/Error)."""
    mode = _MODE_FOR_OVERALL.get(overall)
    if mode:
        override.write(mode)


ACTIVITY_TTL_S = 15.0  # sidan skickar en puls var 5:e s; slutar den gå tillbaka lampan och micro:biten av sig själva


ACTIVITY_MODES = ("game", "gym", "music")


def on_activity(mode: str) -> bool:
    """mode: `game` (någon spelar Mycel), `gym` (ett G.Y.M.-pass pågår) eller `music` (M.E.E.P. är öppet och spelar
    på micro:biten). Visas på LED och micro:bit en kort stund och förnyas av varje puls. Datorlägets läge (gäller
    tills kabeln dras) skrivs aldrig över. Returnerar om det visas."""
    if mode not in ACTIVITY_MODES:
        raise ValueError(mode)
    current = override.read()
    if current is not None and current["mode"] not in ACTIVITY_MODES and current["until"] is None:
        return False
    return override.write(mode, override.now() + ACTIVITY_TTL_S)
