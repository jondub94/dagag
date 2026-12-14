"""Verktygen för telefonläget: vilka som finns och vilka telefoner som sitter i.

Själva anropen görs i `core/safe_exec.py` (den enda vägen till subprocess, CONTRACT.md 6): fast argv, inget skal,
tidsgräns. Anropen som görs är:

    adb devices -l                    (vilka Android-telefoner sitter i)
    idevice_id -l                     (vilka iPhones sitter i)
    idevicepair -u <udid> validate    (är iPhonen ihopparad? bara läsning)
    idevicepair -u <udid> pair        (BARA efter ett uttryckligt klick på "Para ihop")
    bash <DUBAR_DIR>/phone/dubar-phone.sh ...   (själva kollen, har egen vitlista i skriptets huvud)

Serienummer, udid och telefonens namn loggas och sparas aldrig. De lever bara i minnet, och bara udid (för ihopparningen).
"""

from __future__ import annotations

from pathlib import Path

from dagag.core import safe_exec

ANDROID_TOOLS = ("adb",)
IOS_TOOLS = ("idevice_id", "ideviceinfo", "idevicepair")  # idevicediagnostics är valfri (batterihälsa)
APT_PACKAGES = {"adb": "adb", "ios": "libimobiledevice-utils usbmuxd"}

_ADB_STATES = {"device": "ready", "unauthorized": "unauthorized"}


def detect_tools() -> dict[str, bool]:
    return {"adb": all(safe_exec.phone_which(n) for n in ANDROID_TOOLS),
            "ios": all(safe_exec.phone_which(n) for n in IOS_TOOLS)}


def missing_packages(tools: dict[str, bool]) -> list[str]:
    return [APT_PACKAGES[k] for k in ("adb", "ios") if not tools.get(k)]


def list_android() -> list[str]:
    """`adb devices -l` -> tillstånd per telefon (ready/unauthorized/offline/no_permission). Inga serienummer lämnar funktionen."""
    res = safe_exec.adb_devices()
    if not res.ok:
        return []
    states: list[str] = []
    for line in res.stdout.replace("\r", "").splitlines():
        if not line.strip() or line.startswith(("*", "List of devices")):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        states.append("no_permission" if "no permissions" in line else _ADB_STATES.get(parts[1], "offline"))
    return states


def list_ios() -> list[str]:
    """`idevice_id -l` -> udid:er (bara i minnet, bara sådana som ser ut som en udid)."""
    res = safe_exec.idevice_id_list()
    if not res.ok:
        return []
    return [line.strip() for line in res.stdout.splitlines() if safe_exec.valid_udid(line.strip())]


def validate_ios(udid: str) -> bool:
    return safe_exec.idevicepair_validate(udid).ok


def pair_ios(udid: str) -> bool:
    """Verktygets utskrift (som innehåller udid) läses aldrig ut: bara om det gick."""
    return safe_exec.idevicepair_pair(udid).ok


def script_path(dubar_dir: Path) -> Path:
    return dubar_dir / "phone" / "dubar-phone.sh"


def run_script(dubar_dir: Path, out_dir: Path, lang: str, anonymize: bool, host_time_unknown: bool) -> safe_exec.ExecResult:
    return safe_exec.phone_check(str(script_path(dubar_dir)), str(out_dir), lang, anonymize, host_time_unknown)
