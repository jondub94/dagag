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
