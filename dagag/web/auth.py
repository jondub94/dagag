"""Inloggning för nätverksläget: poseditorn och datorläget när Pin sitter i ett vanligt nät.

Direktkabeln och SSH-tunneln behöver ingen inloggning. Manualen, Mycel och G.Y.M. är öppna i nätverket.

Lösenordet ligger som scrypt-hash i /etc/dagag/dagag.env (DAGAG_ADMIN_PASSWORD_HASH), satt med
`sudo dagag web password`. Utan giltig hash går det inte att logga in, och poseditorn och datorläget
svarar inte i nätverket.

Sessioner finns bara i minnet: slumpad token (`secrets.token_urlsafe(32)`), 8 h absolut livstid, ny token
vid varje inloggning, raderas vid utloggning. En omstart av webben loggar ut alla. Cookien bär bara token
(`HttpOnly`, `SameSite=Strict`). Datorn som loggat in får också sin IP-adress godkänd lika länge, så att
startfilen (som körs utanför webbläsaren och saknar cookien) når datorläget från samma dator.

Rate limit på inloggning: 5/min per IP och 10/min totalt, högst 256 IP-adresser i minnet. Högst en
lösenordskontroll åt gången. `check_password_hash` körs alltid, även vid fel användarnamn.

Känd begränsning: HTTP utan TLS. Den som avlyssnar nätet kan läsa lösenordet när någon loggar in.
Lösenordet ska därför vara unikt för D.A.G.A.G.
"""

from __future__ import annotations

import hmac
import os
import secrets
import threading
import time
from collections import OrderedDict, deque
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Callable

COOKIE = "dagag_s"
SESSION_S = 8 * 3600
RATE_PER_IP = 5
RATE_TOTAL = 10
RATE_WINDOW_S = 60.0
RATE_MAX_IPS = 256
MIN_PASSWORD_LEN = 8

# Körs när användarnamnet är fel, så att svaret tar lika lång tid (scrypt av ett slumpat lösenord).
_DUMMY_HASH = ("scrypt:32768:8:1$Qm9nVxwq2tHf8Lz1$"
               "1c7c2b0d5f0c0a3e9f2c6b5f4c3a2e1d0f9e8d7c6b5a49382716051f2e3d4c5b"
               "6a79881726354f4e3d2c1b0a99887766554433221100ffeeddccbbaa99887766")


@dataclass(frozen=True)
class Credentials:
    user: str
    password_hash: str


def credentials_from_env(environ: Mapping[str, str] | None = None) -> Credentials | None:
    """Användare och hash ur miljön (dagag.env via systemd). None om ingen giltig hash är satt."""
    env = os.environ if environ is None else environ
    pw_hash = env.get("DAGAG_ADMIN_PASSWORD_HASH", "").strip().strip("'\"")
    if not pw_hash.startswith("scrypt:") or "BYT-UT" in pw_hash or pw_hash.count("$") != 2:
        return None
    user = env.get("DAGAG_ADMIN_USER", "admin").strip() or "admin"
    return Credentials(user, pw_hash)


def _check_hash(pw_hash: str, password: str) -> bool:
    from werkzeug.security import check_password_hash  # importeras först här, Flask har den redan med sig
    try:
        return check_password_hash(pw_hash, password)
    except (ValueError, TypeError):
        return False


def hash_password(password: str) -> str:
    from werkzeug.security import generate_password_hash
    return generate_password_hash(password, method="scrypt")


class Auth:
    """Sessioner och inloggning i minnet. Trådsäkert; kastar aldrig mot anroparen utom vid fel typer."""

    def __init__(self, credentials: Callable[[], Credentials | None] = credentials_from_env, *,
                 clock: Callable[[], float] = time.monotonic,
                 check: Callable[[str, str], bool] = _check_hash,
                 session_s: float = SESSION_S):
        self._credentials, self._clock, self._check = credentials, clock, check
        self._session_s = session_s
        self._lock = threading.Lock()
        self._hash_gate = threading.Semaphore(1)
        self._sessions: dict[str, tuple[float, str]] = {}  # token -> (går ut, ip)
        self._ips: dict[str, float] = {}  # ip -> går ut
        self._attempts: OrderedDict[str, deque[float]] = OrderedDict()
        self._attempts_all: deque[float] = deque()

    # --- läge ---------------------------------------------------------------------------------

    def configured(self) -> bool:
        return self._credentials() is not None

    # --- rate limit ---------------------------------------------------------------------------

    def _allow_attempt(self, ip: str, now: float) -> bool:
        with self._lock:
            while self._attempts_all and now - self._attempts_all[0] >= RATE_WINDOW_S:
                self._attempts_all.popleft()
            q = self._attempts.get(ip)
            if q is None:
                q = deque()
                self._attempts[ip] = q
                while len(self._attempts) > RATE_MAX_IPS:
                    self._attempts.popitem(last=False)
            else:
                self._attempts.move_to_end(ip)
            while q and now - q[0] >= RATE_WINDOW_S:
                q.popleft()
            if len(q) >= RATE_PER_IP or len(self._attempts_all) >= RATE_TOTAL:
                return False
            q.append(now)
            self._attempts_all.append(now)
            return True

    # --- inloggning ---------------------------------------------------------------------------

    def login(self, user: object, password: object, ip: str) -> tuple[str, str | None]:
        """Returnerar (resultat, token). resultat: 'ok', 'wrong', 'rate', 'off'."""
        creds = self._credentials()
        if creds is None:
            return "off", None
        if not isinstance(user, str) or not isinstance(password, str) or len(password) > 1024 or len(user) > 128:
            return "wrong", None
        now = self._clock()
        if not self._allow_attempt(ip, now):
            return "rate", None
        user_ok = hmac.compare_digest(user.strip().encode(), creds.user.encode())
        with self._hash_gate:  # en scrypt åt gången: en Pi 2 ska inte gå att dränka
            pw_ok = self._check(creds.password_hash if user_ok else _DUMMY_HASH, password)
        if not (user_ok and pw_ok):
            return "wrong", None
        token = secrets.token_urlsafe(32)
        expires = self._clock() + self._session_s
        with self._lock:
            self._purge(self._clock())
            self._sessions[token] = (expires, ip)
            self._ips[ip] = max(self._ips.get(ip, 0.0), expires)
        return "ok", token

    def logout(self, token: object) -> None:
        if not isinstance(token, str):
            return
        with self._lock:
            entry = self._sessions.pop(token, None)
            if entry is None:
                return
            ip = entry[1]
            if not any(other_ip == ip for _, other_ip in self._sessions.values()):
                self._ips.pop(ip, None)

    def _purge(self, now: float) -> None:
        for tok in [t for t, (exp, _) in self._sessions.items() if exp <= now]:
            del self._sessions[tok]
        for ip in [i for i, exp in self._ips.items() if exp <= now]:
            del self._ips[ip]

    def allowed(self, token: object, ip: str) -> bool:
        """Inloggad: giltig session-cookie från samma IP, eller en IP som loggat in (för startfilen)."""
        if not self.configured():
            return False
        now = self._clock()
        with self._lock:
            self._purge(now)
            if isinstance(token, str) and token in self._sessions:
                exp, sess_ip = self._sessions[token]
                if exp > now and sess_ip == ip:
                    return True
            return self._ips.get(ip, 0.0) > now

    def sessions(self) -> int:
        with self._lock:
            self._purge(self._clock())
            return len(self._sessions)


ENV_FILE = "/etc/dagag/dagag.env"


def set_env_values(path: str | os.PathLike, values: Mapping[str, str]) -> None:
    """Byter (eller lägger till) rader `NYCKEL='värde'` i env-filen. Övriga rader, ägare och rättigheter
    behålls. Enkla citattecken gör att systemd läser `$` i hashen bokstavligt."""
    from pathlib import Path

    from dagag.core import atomic

    target = Path(path)
    for key, value in values.items():
        if not key.isidentifier() or "'" in value or "\n" in value:
            raise ValueError(f"ogiltigt värde för {key}")
    try:
        old = target.read_text(encoding="utf-8")
        st = target.stat()
    except FileNotFoundError:
        old, st = "", None
    lines, seen = [], set()
    for line in old.splitlines():
        key = line.split("=", 1)[0].strip() if "=" in line and not line.lstrip().startswith("#") else None
        if key in values:
            if key not in seen:
                lines.append(f"{key}='{values[key]}'")
                seen.add(key)
            continue
        lines.append(line)
    lines.extend(f"{k}='{v}'" for k, v in values.items() if k not in seen)
    atomic.write_text(target, "\n".join(lines) + "\n", mode=(st.st_mode & 0o777) if st else 0o640)
    if st is not None:
        try:
            os.chown(target, st.st_uid, st.st_gid)
        except PermissionError:
            pass


__all__ = ["ENV_FILE", "set_env_values", "COOKIE", "MIN_PASSWORD_LEN", "SESSION_S", "Auth", "Credentials", "credentials_from_env",
           "hash_password"]
