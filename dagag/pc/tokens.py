"""Token för datorläget (CONTRACT.md 12b.5, docs/PC-MODE-API.md).

- `secrets.token_urlsafe(32)`, bara i webbprocessens minne, utgångstid = `pc_token_ttl_s`.
- Tillstånd: waiting (godkänt) -> running (zip hämtad) -> done (uppladdat). `expired` = utgången eller okänd.
- Uppladdning är en engångshandling: `claim_upload` tar token atomiskt, `finish` eller `release` avslutar.
- Max 20 giltiga token samtidigt, den äldsta slängs. Omstart av processen gör alla token ogiltiga.
- Trådsäker (waitress kör flera trådar). `on_change(state)` anropas efter att låset släppts.
"""

from __future__ import annotations

import re
import secrets
import threading
import time
from dataclasses import dataclass, replace
from typing import Callable

from dagag.pc.launcher import Params

MAX_VALID = 20
MAX_TOTAL = 100  # färdiga (done) token sparas till de går ut, men aldrig fler än så här
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")

WAITING, RUNNING, UPLOADING, DONE = "waiting", "running", "uploading", "done"
_VALID = (WAITING, RUNNING, UPLOADING)


@dataclass(frozen=True)
class Token:
    value: str
    params: Params
    created: float
    expires: float
    state: str = WAITING
    run_id: int | None = None
    before_upload: str = WAITING


def looks_like_token(value: object) -> bool:
    return isinstance(value, str) and bool(TOKEN_RE.match(value))


class TokenStore:
    def __init__(self, clock: Callable[[], float] = time.monotonic,
                 on_change: Callable[[str], None] | None = None):
        self._clock = clock
        self._on_change = on_change
        self._lock = threading.Lock()
        self._tokens: dict[str, Token] = {}

    # --- hjälpare (anropas med låset taget) -----------------------------------

    def _purge(self, events: list[str]) -> None:
        now = self._clock()
        for value in [v for v, t in self._tokens.items() if now >= t.expires]:
            if self._tokens.pop(value).state != DONE:
                events.append("expired")

    def _live(self, value: object) -> Token | None:
        if not looks_like_token(value):
            return None
        tok = self._tokens.get(value)
        if tok is None or self._clock() >= tok.expires:
            return None
        return tok

    def _emit(self, events: list[str]) -> None:
        if self._on_change:
            for state in events:
                self._on_change(state)

    # --- API --------------------------------------------------------------------

    def create(self, params: Params, ttl_s: int) -> Token:
        events: list[str] = []
        with self._lock:
            self._purge(events)
            valid = sorted((t for t in self._tokens.values() if t.state in _VALID), key=lambda t: t.created)
            while len(valid) >= MAX_VALID:
                del self._tokens[valid.pop(0).value]
            while len(self._tokens) >= MAX_TOTAL:
                oldest = min(self._tokens.values(), key=lambda t: t.created)
                del self._tokens[oldest.value]
            now = self._clock()
            tok = Token(secrets.token_urlsafe(32), params, now, now + ttl_s)
            self._tokens[tok.value] = tok
            events.append("waiting")
        self._emit(events)
        return tok

    def get(self, value: object) -> Token | None:
        """Token som ännu kan användas (waiting/running), annars None. Ändrar inget."""
        events: list[str] = []
        with self._lock:
            self._purge(events)
            tok = self._live(value)
            result = tok if tok is not None and tok.state in (WAITING, RUNNING) else None
        self._emit(events)
        return result

    def mark_running(self, value: object) -> Token | None:
        """Zipen hämtas: waiting -> running. Returnerar token (waiting eller running), annars None."""
        events: list[str] = []
        with self._lock:
            self._purge(events)
            tok = self._live(value)
            if tok is None or tok.state not in (WAITING, RUNNING):
                result = None
            elif tok.state == WAITING:
                result = replace(tok, state=RUNNING)
                self._tokens[tok.value] = result
                events.append("running")
            else:
                result = tok
        self._emit(events)
        return result

    def claim_upload(self, value: object) -> Token | None:
        """Tar token för en uppladdning (engångs). Två samtidiga uppladdningar kan inte båda lyckas."""
        events: list[str] = []
        with self._lock:
            self._purge(events)
            tok = self._live(value)
            if tok is None or tok.state not in (WAITING, RUNNING):
                result = None
            else:
                result = replace(tok, state=UPLOADING, before_upload=tok.state)
                self._tokens[tok.value] = result
        self._emit(events)
        return result

    def release(self, value: str) -> None:
        """Uppladdningen misslyckades: token kan användas igen."""
        with self._lock:
            tok = self._tokens.get(value)
            if tok is not None and tok.state == UPLOADING:
                self._tokens[value] = replace(tok, state=tok.before_upload)

    def finish(self, value: str, run_id: int) -> None:
        events: list[str] = []
        with self._lock:
            tok = self._tokens.get(value)
            if tok is not None and tok.state == UPLOADING:
                self._tokens[value] = replace(tok, state=DONE, run_id=run_id)
                events.append("done")
        self._emit(events)

    def status(self, value: object) -> tuple[str, int | None]:
        """(state, run_id) för /pc/status. Okänd eller utgången token = ("expired", None)."""
        events: list[str] = []
        with self._lock:
            self._purge(events)
            tok = self._live(value)
        self._emit(events)
        if tok is None:
            return "expired", None
        state = RUNNING if tok.state == UPLOADING else tok.state
        return state, tok.run_id
