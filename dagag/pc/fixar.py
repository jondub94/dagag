"""F.I.X.A.R. i datorläget (CONTRACT.md 12b.9, docs/PC-MODE-API.md).

F.I.X.A.R. är ett separat verktyg som ligger i D.U.B.A.R.-mappen och körs på datorn. Den här modulen är lådans sida
av samtalet och bygger på tre regler (spec §"Three rules"):

1. Inget körs utan ett uttryckligt ja. Standardsvaret är nej. Förslag som inte besvaras inom `ANSWER_TIMEOUT_S` blir nej.
2. Bara risk `low` får köras. Pin tar inte emot ett ja för något annat.
3. D.A.G.A.G. kör aldrig något på distans och skapar aldrig förslag eller kommandon själv. Förslagen kommer
   från F.I.X.A.R. på datorn (med en engångs-nonce per förslag). Pin lagrar dem i minnet, visar dem i webbsidan
   och kan bara vända `pending` till `yes` eller `no` en enda gång, när personen vid datorn klickar.
   Kommandotexten lämnar aldrig lådan åt något annat håll än till sidan, och sparas inte i databasen.

Allt här är rena funktioner och små dataklasser utan lås: `TokenStore` (tokens.py) håller sitt lås när den anropar dem.
Alla fält kontrolleras strikt. Fel ger `FixarError(status, meddelande)`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from dagag.sanitize import clean

NONCE_RE = re.compile(r"[0-9a-f]{32}")  # fullmatch: `$` släpper igenom ett avslutande radbyte, fullmatch gör det inte
FIX_ID_RE = re.compile(r"FIX_[A-Z0-9_]{1,60}")
SHA256_RE = re.compile(r"[0-9a-fA-F]{64}")

RISKS = ("low", "medium", "high")
# Resultat som F.I.X.A.R. rapporterar per förslag. De tre första förutsätter att personen sa ja.
RAN_RESULTS = ("fixed", "still_there", "failed")
RESULTS = RAN_RESULTS + ("skipped", "declined", "not_allowed")
UNDO_RESULTS = ("done", "failed", "declined")
ANSWERS = ("pending", "yes", "no")

LIMITS = {"title": 120, "explain": 600, "warn": 300, "command": 500}
MAX_PROPOSALS = 30           # förslag (inklusive ångra-förslag) per token
ANSWER_TIMEOUT_S = 600       # F.I.X.A.R. väntar högst 10 minuter; därefter är svaret nej
FIXAR_TTL_S = 1800           # så länge en token får användas för fixar efter uppladdningen
# Lägeshändelser (type "status"): F.I.X.A.R. och startprogrammet berättar var de är. Bara visning i webbsidan.
STAGES = ("starting", "checking", "nothing_to_fix", "proposals", "waiting_answer", "waiting_admin", "admin_declined",
          "running", "verifying", "done", "error")
MAX_EVENTS = 200             # äldsta slängs när fler kommer
EVENT_TEXT_MAX = 200
MAX_ITEMS = 60               # poster i slutloggen
PROPOSE_MAX_BYTES = 8 * 1024
RESULT_MAX_BYTES = 4 * 1024
LOG_MAX_BYTES = 64 * 1024
DECIDE_MAX_BYTES = 512


class FixarError(Exception):
    """Ett fel som ska bli ett HTTP-svar: `status` och en rad `message`."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


# --- kontroll av inkommande kroppar --------------------------------------------------------------


def _obj(body: object, what: str) -> dict:
    if not isinstance(body, dict):
        raise FixarError(400, f"{what} måste vara ett JSON-objekt")
    return body


def _nonce(value: object, name: str = "nonce") -> str:
    if not isinstance(value, str) or not NONCE_RE.fullmatch(value):
        raise FixarError(400, f"{name} måste vara 32 små hexadecimala tecken")
    return value


def _text(body: dict, key: str, *, required: bool) -> str:
    """Sträng med längdgräns. För lång text avvisas (inte klipps) och styrtecken tas bort."""
    value = body.get(key)
    if not isinstance(value, str):
        raise FixarError(400, f"{key} måste vara en sträng")
    if len(value) > LIMITS[key]:
        raise FixarError(400, f"{key} är för långt (högst {LIMITS[key]} tecken)")
    text = clean(value, LIMITS[key])
    if required and not text.strip():
        raise FixarError(400, f"{key} får inte vara tomt")
    return text


def parse_proposal(body: object) -> dict:
    """Kroppen i POST /pc/fixar/propose -> sanerade fält."""
    b = _obj(body, "kroppen")
    command = b.get("command")
    if not isinstance(command, str) or not command.strip():
        raise FixarError(400, "command måste vara en icke-tom sträng")
    if len(command) > LIMITS["command"]:
        raise FixarError(400, f"command är för långt (högst {LIMITS['command']} tecken)")
    if clean(command, LIMITS["command"]) != command:
        # Kommandot visas exakt som det är. Ändrar saneringen något är det inte det som F.I.X.A.R. tänker köra.
        raise FixarError(400, "command innehåller styrtecken")
    fix_id = b.get("fix_id")
    if not isinstance(fix_id, str) or not FIX_ID_RE.fullmatch(fix_id):
        raise FixarError(400, "fix_id måste se ut som FIX_NAMN (A-Z, 0-9, _)")
    risk = b.get("risk")
    if not isinstance(risk, str) or risk not in RISKS:
        raise FixarError(400, "risk måste vara low, medium eller high")
    if not isinstance(b.get("admin"), bool):
        raise FixarError(400, "admin måste vara true eller false")
    return {
        "nonce": _nonce(b.get("nonce")),
        "fix_id": fix_id,
        "title": _text(b, "title", required=True),
        "explain": _text(b, "explain", required=True),
        "warn": _text(b, "warn", required=False),
        "risk": risk,
        "admin": b["admin"],
        "command": command,
    }


def parse_decide(body: object) -> tuple[str, str]:
    b = _obj(body, "kroppen")
    answer = b.get("answer")
    if not isinstance(answer, str) or answer not in ("yes", "no"):
        raise FixarError(400, "answer måste vara yes eller no")
    return _nonce(b.get("nonce")), answer


def _s(value: object, limit: int) -> str:
    """Valfri sträng i en logg: allt annat än en sträng blir tomt, resten saneras och klipps."""
    return clean(value, limit) if isinstance(value, str) else ""


def _strings(value: object, limit: int, count: int) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [_s(v, limit) for v in value[:count] if isinstance(v, str)]


def parse_result(body: object) -> dict:
    """{type:'result', nonce, fix_id, result, error}"""
    b = _obj(body, "kroppen")
    fix_id = b.get("fix_id")
    if not isinstance(fix_id, str) or not FIX_ID_RE.fullmatch(fix_id):
        raise FixarError(400, "fix_id måste se ut som FIX_NAMN (A-Z, 0-9, _)")
    result = b.get("result")
    if not isinstance(result, str) or result not in RESULTS:
        raise FixarError(400, "result måste vara " + ", ".join(RESULTS))
    return {"nonce": _nonce(b.get("nonce")), "fix_id": fix_id, "result": result, "error": _s(b.get("error"), 300)}


def parse_status(body: object) -> tuple[str, str]:
    """{type:'status', stage, text} -> (stage, sanerad text). stage måste vara en av STAGES."""
    b = _obj(body, "kroppen")
    stage, text = b.get("stage"), b.get("text", "")
    if not isinstance(stage, str) or stage not in STAGES:
        raise FixarError(400, "stage måste vara en av " + ", ".join(STAGES))
    if not isinstance(text, str):
        raise FixarError(400, "text måste vara en sträng")
    if len(text) > EVENT_TEXT_MAX:
        raise FixarError(400, f"text är för lång (högst {EVENT_TEXT_MAX} tecken)")
    return stage, clean(text, EVENT_TEXT_MAX)


def nothing_to_fix_log() -> dict:
    """Minimal slutlogg när F.I.X.A.R. (eller dess -Check) säger att inget kan fixas: sessionen stängs utan förslag."""
    log = parse_final({"log": {"tool": "F.I.X.A.R.", "items": [], "exit_code": 0}})
    log["nothing_to_fix"] = True
    return log


def _parse_item(item: object) -> dict:
    if not isinstance(item, dict):
        raise FixarError(400, "items måste vara objekt")
    fix_id = item.get("fix_id")
    if not isinstance(fix_id, str) or not FIX_ID_RE.fullmatch(fix_id):
        raise FixarError(400, "items[].fix_id måste se ut som FIX_NAMN")
    result = item.get("result")
    if not isinstance(result, str) or result not in RESULTS:
        raise FixarError(400, "items[].result är ogiltigt")
    answer = item.get("answer")
    if answer is not None and (not isinstance(answer, str) or answer not in ("yes", "no", "timeout")):
        raise FixarError(400, "items[].answer är ogiltigt")
    nonce = item.get("nonce")
    if nonce is not None:
        nonce = _nonce(nonce, "items[].nonce")
    seconds = item.get("seconds")
    seconds = round(float(seconds), 1) if isinstance(seconds, (int, float)) and not isinstance(seconds, bool) \
        and 0 <= seconds <= 86400 else 0
    undo = item.get("undo")
    undo_out = None
    if undo is not None:
        if not isinstance(undo, dict):
            raise FixarError(400, "items[].undo måste vara ett objekt")
        u_result = undo.get("result")
        u_answer = undo.get("answer")
        u_nonce = undo.get("nonce")
        if not isinstance(u_result, str) or u_result not in UNDO_RESULTS:
            raise FixarError(400, "items[].undo.result är ogiltigt")
        undo_out = {"answer": u_answer if u_answer in ("yes", "no", "timeout") else None, "result": u_result,
                    "error": _s(undo.get("error"), 300),
                    "nonce": _nonce(u_nonce, "items[].undo.nonce") if u_nonce is not None else None}
    return {"fix_id": fix_id, "matches": _strings(item.get("matches"), 80, 10), "answer": answer, "result": result,
            "error": _s(item.get("error"), 300), "started": _s(item.get("started"), 40), "seconds": seconds,
            "verified": item.get("verified") is True, "nonce": nonce, "undo": undo_out}


def parse_final(body: object) -> dict:
    """{type:'final', log:{...}} -> sanerad slutlogg. Okända nycklar kastas. Sökvägen till rapporten sparas inte."""
    log = _obj(_obj(body, "kroppen").get("log"), "log")
    if log.get("tool") != "F.I.X.A.R.":
        raise FixarError(400, "log.tool måste vara F.I.X.A.R.")
    items = log.get("items")
    if items is None:
        items = []
    if not isinstance(items, list) or len(items) > MAX_ITEMS:
        raise FixarError(400, f"log.items måste vara en lista med högst {MAX_ITEMS} poster")
    lib = log.get("library") if isinstance(log.get("library"), dict) else {}
    sha = lib.get("sha256")
    invalid = []
    for entry in (log.get("invalid_entries") if isinstance(log.get("invalid_entries"), list) else [])[:50]:
        if isinstance(entry, dict):
            invalid.append({"id": _s(entry.get("id"), 80), "reason": _s(entry.get("reason"), 200)})
        elif isinstance(entry, str):
            invalid.append({"id": _s(entry, 80), "reason": ""})
    code = log.get("exit_code")
    return {
        "tool": "F.I.X.A.R.",
        "version": _s(log.get("version"), 32),
        "computer": _s(log.get("computer"), 63),
        "started": _s(log.get("started"), 40),
        "finished": _s(log.get("finished"), 40),
        "mode": _s(log.get("mode"), 32),
        "language": log.get("language") if log.get("language") in ("sv", "en") else "",
        "admin": log.get("admin") is True,
        "anonymized": log.get("anonymized") is True,
        "report_version": _s(log.get("report_version"), 32),
        "library": {"version": _s(lib.get("version"), 40),
                    "sha256": sha.lower() if isinstance(sha, str) and SHA256_RE.fullmatch(sha) else ""},
        "invalid_entries": invalid,
        "items": [_parse_item(i) for i in items],
        "exit_code": code if isinstance(code, int) and not isinstance(code, bool) and 0 <= code <= 255 else None,
    }


# --- sessionen: förslag i minnet för en token ----------------------------------------------------


@dataclass
class Proposal:
    nonce: str
    fix_id: str
    title: str
    explain: str
    warn: str
    risk: str
    admin: bool
    command: str  # bara i minnet; sparas aldrig i databasen eller rapporterna
    created: float
    answer: str = "pending"
    timed_out: bool = False
    result: str | None = None
    error: str = ""

    def view(self) -> dict:
        """Till webbsidan (bara den får se kommandot)."""
        return {"nonce": self.nonce, "fix_id": self.fix_id, "title": self.title, "explain": self.explain,
                "warn": self.warn, "risk": self.risk, "admin": self.admin, "command": self.command,
                "answer": self.answer, "timed_out": self.timed_out, "result": self.result, "error": self.error}

    def stored(self) -> dict:
        """Till körningen (databas och rapporter): inget kommando, ingen förklaring."""
        return {"nonce": self.nonce, "fix_id": self.fix_id, "title": self.title, "risk": self.risk,
                "admin": self.admin, "answer": self.answer, "timed_out": self.timed_out,
                "result": self.result, "error": self.error}


@dataclass
class Session:
    """Förslagen för en token (en körning). Skapas när uppladdningen är klar och token ska användas för fixar."""

    run_id: int
    client_ip: str
    started: float
    proposals: dict[str, Proposal] = field(default_factory=dict)
    final: dict | None = None
    events: list[dict] = field(default_factory=list)

    def add_event(self, stage: str, text: str, now: float) -> None:
        self.events.append({"stage": stage, "text": text, "at": int(max(0, now - self.started))})
        del self.events[:-MAX_EVENTS]

    def _age(self, p: Proposal, now: float) -> None:
        # Regel 1: tiden går ut = nej. Ett förslag får aldrig bli ja efter det.
        if p.answer == "pending" and now - p.created >= ANSWER_TIMEOUT_S:
            p.answer, p.timed_out = "no", True

    def _get(self, nonce: str, now: float) -> Proposal:
        p = self.proposals.get(nonce)
        if p is None:
            raise FixarError(404, "okänd nonce")
        self._age(p, now)
        return p

    def propose(self, fields: dict, now: float) -> Proposal:
        if self.final is not None:
            raise FixarError(409, "F.I.X.A.R. är redan klar")
        if fields["nonce"] in self.proposals:
            raise FixarError(409, "nonce används redan")
        if len(self.proposals) >= MAX_PROPOSALS:
            raise FixarError(429, f"för många förslag (högst {MAX_PROPOSALS} per körning)")
        p = Proposal(created=now, **fields)
        self.proposals[p.nonce] = p
        return p

    def answer_of(self, nonce: str, now: float) -> str:
        return self._get(nonce, now).answer

    def decide(self, nonce: str, answer: str, now: float) -> Proposal:
        """pending -> yes/no, en enda gång. Det här är den enda vägen till ett ja."""
        p = self._get(nonce, now)
        if p.answer != "pending":
            raise FixarError(409, "förslaget är redan besvarat" + (" (tiden gick ut)" if p.timed_out else ""))
        if p.result is not None:
            raise FixarError(409, "förslaget är redan avslutat")
        if answer == "yes" and p.risk != "low":
            raise FixarError(409, "bara fixar med låg risk får köras")  # regel 2
        p.answer = answer
        return p

    def record_result(self, fields: dict, now: float) -> Proposal:
        p = self._get(fields["nonce"], now)
        if p.fix_id != fields["fix_id"]:
            raise FixarError(400, "fix_id hör inte till nonce")
        if p.result is not None:
            raise FixarError(409, "resultatet är redan rapporterat")
        if fields["result"] in RAN_RESULTS and p.answer != "yes":
            raise FixarError(409, "ett resultat av en körd fix kräver att svaret var ja")
        if p.answer == "pending":
            p.answer = "no"  # F.I.X.A.R. har gått vidare: ett sent klick får inte bli ja
        p.result, p.error = fields["result"], fields["error"]
        return p

    def finish(self, log: dict, now: float) -> None:
        """Slutloggen kom. Allt som inte besvarats stängs som nej, och resultat som saknas fylls i från loggen."""
        for p in self.proposals.values():
            self._age(p, now)
            if p.answer == "pending":
                p.answer = "no"
        by_nonce = {}
        for item in log["items"]:
            if item["nonce"]:
                by_nonce[item["nonce"]] = (item["result"], item["error"])
            if item["undo"] and item["undo"]["nonce"]:
                by_nonce[item["undo"]["nonce"]] = (item["undo"]["result"], item["undo"]["error"])
        for p in self.proposals.values():
            if p.result is None and p.nonce in by_nonce:
                p.result, p.error = by_nonce[p.nonce]
        self.final = log

    # --- vyer ---

    def view(self, now: float) -> dict:
        for p in self.proposals.values():
            self._age(p, now)
        return {"proposals": [p.view() for p in self.proposals.values()], "final": self.final,
                "events": list(self.events)}

    def stored(self, now: float) -> dict:
        """Det som sparas i körningen (`result_json["fixar"]`)."""
        for p in self.proposals.values():
            self._age(p, now)
        return {"offered": True, "state": "done" if self.final is not None else "fixing",
                "items": [p.stored() for p in self.proposals.values()], "final": self.final}


# --- sammanfattning för TXT-rapporten och historiken -----------------------------------------------

RESULT_TEXT = {
    "sv": {"fixed": "fixat", "still_there": "finns kvar", "failed": "misslyckades", "skipped": "hoppades över",
           "declined": "du sa nej (eller ingen svarade)", "not_allowed": "kräver IT (gjordes inte)"},
}


def summarize(fixar: dict | None) -> dict:
    """Räknar resultaten: {"offered", "state", "fixed": [titel], "counts": {resultat: antal}, "lines": [(titel, fix_id, resultat, fel)]}.

    Slutloggen gäller när den finns (den har även poster som aldrig blev förslag, t.ex. råd om att kontakta IT).
    Titlar kommer från förslagen; saknas titel används fix_id."""
    if not isinstance(fixar, dict) or not fixar.get("offered"):
        return {"offered": False, "state": None, "fixed": [], "counts": {}, "lines": []}
    titles = {i.get("fix_id"): i.get("title") for i in fixar.get("items") or []}
    final = fixar.get("final")
    if isinstance(final, dict):
        rows = [(i["fix_id"], i["result"], i.get("error") or "") for i in final.get("items") or []]
    else:
        rows = [(i["fix_id"], i["result"], i.get("error") or "") for i in fixar.get("items") or [] if i.get("result")]
    lines = [(titles.get(fid) or fid, fid, res, err) for fid, res, err in rows]
    counts: dict[str, int] = {}
    for _t, _f, res, _e in lines:
        counts[res] = counts.get(res, 0) + 1
    return {"offered": True, "state": fixar.get("state"), "fixed": [t for t, _f, r, _e in lines if r == "fixed"],
            "counts": counts, "lines": lines}
