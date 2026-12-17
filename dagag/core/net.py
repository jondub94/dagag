"""Den ENDA vägen till socket i Dagag (CONTRACT.md 6.1).

tcp_connect validerar mål och port på samma sätt som safe_exec och returnerar ett
ExecResult. Kastar aldrig.
"""

from __future__ import annotations

import socket
import time

from dagag.core.safe_exec import ExecResult, ValidationError, _record, v_int, v_target


def tcp_connect(host: str, port: int, timeout_s: float = 3.0) -> ExecResult:
    argv = ("tcp_connect", str(host), str(port))
    try:
        target = v_target(host)
        v_int(port, 1, 65535, "port")
        if isinstance(timeout_s, bool) or not 0.1 <= float(timeout_s) <= 30:
            raise ValidationError("timeout_s måste vara 0.1–30")
    except ValidationError as exc:
        return _record(ExecResult(False, -1, "", "", f"validation: {exc}", 0, argv))

    start = time.monotonic()

    def done(ok: bool, error: str | None, out: str = "") -> ExecResult:
        return _record(ExecResult(ok, 0 if ok else 1, out, "", error, int((time.monotonic() - start) * 1000), argv))

    try:
        infos = socket.getaddrinfo(target, port, socket.AF_INET, socket.SOCK_STREAM)
    except socket.gaierror:
        return done(False, "dns: name not resolved")
    except OSError as exc:
        return done(False, f"unavailable: {exc}")
    if not infos:
        return done(False, "dns: name not resolved")
    addr = infos[0][4]
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(float(timeout_s))
    try:
        sock.connect(addr)
        return done(True, None, f"{addr[0]}:{addr[1]}")
    except socket.timeout:
        return done(False, "timeout")
    except ConnectionRefusedError:
        return done(False, "refused")
    except PermissionError as exc:
        return done(False, f"unavailable: {exc}")
    except OSError as exc:
        return done(False, f"error: {exc.strerror or exc}")
    finally:
        sock.close()


# --- lokala unix-datagram (tonkanalen M.E.E.P. -> fältläget, dagag/field/notes.py) ----------------------------
# Bara inom lådan: en sökväg i /run/dagag, aldrig nätverket. Samlade här så att socket bara importeras i den här filen.

def unix_dgram_send(sock_path: str, data: bytes) -> bool:
    """Skickar ett datagram till en lokal unix-socket utan att vänta. False om ingen lyssnar. Kastar aldrig."""
    sock = None
    try:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        sock.setblocking(False)
        sock.sendto(data, sock_path)
        return True
    except OSError:
        return False
    finally:
        if sock is not None:
            sock.close()


def unix_dgram_bind(sock_path: str) -> socket.socket:
    """En icke-blockerande unix-datagramsocket bunden till sock_path. Kastar OSError om det inte går."""
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    try:
        sock.setblocking(False)
        sock.bind(sock_path)
    except OSError:
        sock.close()
        raise
    return sock
