"""Flask-appen: datorläget (CONTRACT.md 12b och 18, docs/PC-MODE-API.md).

`create_app(...)` är en fabrik så att tester kan byta ut villkorskontrollen, klockorna, DUBAR-katalogen och
databasen. Alla routes svarar 404 om villkoren i 12b.2 inte är uppfyllda (kontrolleras före allt annat).
Datorlägets routes kräver ingen inloggning.

TODO (steg 5): admin-dashboarden (`/`, `/runs`, `/login` ...) läggs till här och svarar 404 om `web_enabled`=0.
Det är inte byggt än. Den får inte ändra något i /pc-flödet.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from contextlib import closing
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Callable

from flask import Flask, Response, abort, g, jsonify, make_response, redirect, request, send_from_directory
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from dagag import __version__, config, paths
from dagag.core import atomic, db
from dagag.mascot import overrides
from dagag.mascot.poses import POSE_NAMES
from dagag.pc import bundle, fixar, hooks, launcher, store, tokens, validate
from dagag.pc.conditions import NOT_OK, BoxState, Conditions, is_loopback_client
from dagag.phone.service import BadIndex, Busy, PhoneService, Unavailable
from dagag.reports import retention
from dagag.web import auth as web_auth
from dagag.web import hub

STATIC_DIR = Path(__file__).resolve().parent / "static" / "pc"
POSER_DIR = Path(__file__).resolve().parent / "static" / "poser"
MANUAL_DIR = Path(__file__).resolve().parent / "static" / "manual"
SPEL_DIR = Path(__file__).resolve().parent / "static" / "spel"
GYM_DIR = Path(__file__).resolve().parent / "static" / "gym"
LOGIN_DIR = Path(__file__).resolve().parent / "static" / "login"
MEEP_DIR = Path(__file__).resolve().parent / "static" / "meep"
UPLINK_DIR = Path(__file__).resolve().parent / "static" / "uplink"

# Sidor som också svarar genom en SSH-tunnel (klienten är 127.0.0.1 på Pin), även när Pin sitter i ett
# vanligt nät. Datorläget (/pc) gör det aldrig: datorn som undersöks måste sitta på direktkabel.
# Undantaget är /pc/static/, där typsnittet och maskotbilderna som de andra sidorna använder ligger.
TUNNEL_PREFIXES = ("/manual", "/gym", "/spel", "/spelen", "/meep", "/uplink", "/poser")
TUNNEL_PC_STATIC = "/pc/static/"
TUNNEL_BOX = BoxState(False, reason="ssh-tunnel")


# Nätverksläget (Pin i ett vanligt nät): de här sidorna är öppna för alla, poseditorn och datorläget kräver
# inloggning (dagag/web/auth.py). /login och /logout måste alltid gå att nå.
LAN_PUBLIC_PREFIXES = ("/manual", "/gym", "/spel", "/spelen", "/meep", "/uplink")
LAN_LOGIN_PREFIXES = ("/poser", "/pc")
LOGIN_PATHS = ("/login", "/logout")
PUBLIC_BOX = BoxState(False, reason="öppen sida")


def _under(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(path == p or path.startswith(p + "/") for p in prefixes)


def lan_public_path(path: str, method: str) -> bool:
    """Får sökvägen svara vem som helst i nätverket, utan inloggning?"""
    if path == "/" and method in ("GET", "HEAD"):  # startsidan
        return True
    if _under(path, LAN_PUBLIC_PREFIXES):
        return True
    return method in ("GET", "HEAD") and path.startswith(TUNNEL_PC_STATIC)


def tunnel_path_allowed(path: str, method: str) -> bool:
    """Får den här sökvägen svara en klient som kommer genom SSH-tunneln?"""
    if path == "/" and method in ("GET", "HEAD"):  # startsidan
        return True
    if any(path == p or path.startswith(p + "/") for p in TUNNEL_PREFIXES):
        return True
    return method in ("GET", "HEAD") and path.startswith(TUNNEL_PC_STATIC)
SPEL_MAX_BYTES = 1024
_SPEL_SEED_RE = re.compile(r"[A-Za-z0-9-]{1,24}")
START_MAX_BYTES = 4096
PHONE_MAX_BYTES = 1024
POSER_MAX_BYTES = 512 * 1024  # med lager; 8 lager i värsta fall är långt över 64 KB
_BROWSERS = (("edge", re.compile(r"Edg(e|A|iOS)?/")), ("firefox", re.compile(r"Firefox/|FxiOS/")),
             ("chrome", re.compile(r"Chrome/|CriOS/")), ("safari", re.compile(r"Safari/")))


def _detect_os(user_agent: str) -> str:
    ua = user_agent.lower()
    if "windows" in ua:
        return "windows"
    if "macintosh" in ua or "mac os x" in ua:
        return "mac"
    if "linux" in ua or "x11" in ua:
        return "linux"
    return "windows"


def _detect_browser(user_agent: str) -> str:
    for name, pattern in _BROWSERS:
        if pattern.search(user_agent):
            return name
    return "other"


def _detect_lang(accept_language: str) -> str:
    first = accept_language.split(",")[0].strip().lower()
    return "sv" if first == "sv" or first.startswith("sv-") or first.startswith("sv;") else "en"


def _json_error(message: str, status: int) -> Response:
    resp = jsonify({"error": message})
    resp.status_code = status
    return resp


def create_app(*, conditions: Callable[[str], BoxState] | None = None,
               wall: Callable[[], datetime] | None = None,
               clock: Callable[[], float] = time.monotonic,
               dubar_dir: Path | None = None,
               port: int | None = None,
               db_connect: Callable[[], db.CountingConnection] | None = None,
               static_dir: Path | None = None,
               poser_dir: Path | None = None,
               spel_dir: Path | None = None,
               on_state: Callable[[str], None] | None = None,
               on_result: Callable[[str], None] | None = None,
               tunnel: Callable[[str], bool] | None = None,
               lan: Callable[[str], BoxState] | None = None,
               auth: web_auth.Auth | None = None,
               lan_public: bool | None = None) -> Flask:
    """Bygger appen. Allt som tester vill styra går att skicka in; utan argument används riktiga värden.

    conditions: funktion (klientadress) -> BoxState. Standard: `Conditions().check` (12b.2).
    dubar_dir:  katalog med DUBAR (standard `paths.DUBAR_DIR`).
    static_dir: katalogen med datorlägets sidor (standard dagag/web/static/pc).
    poser_dir:  katalogen med poseditorn (standard dagag/web/static/poser).
    spel_dir:   katalogen med spelet Mycel (standard dagag/web/static/spel).
    port:       porten som skrivs in i startfilerna (standard DAGAG_BIND_PORT, annars 8080).
    tunnel:     funktion (klientadress) -> bool för SSH-tunneln. Standard: `is_loopback_client` när
                `conditions` inte skickas in, annars av (så att tester med egna villkor styr allt själva).
    lan:        funktion (klientadress) -> BoxState för nätverksläget. Standard: `Conditions().check_lan`
                när `conditions` inte skickas in, annars av.
    auth:       inloggningen för nätverksläget. Standard: lösenordet ur dagag.env när `conditions` inte
                skickas in, annars ingen (ingen kan logga in).
    lan_public: manualen, Mycel och G.Y.M. öppna för alla i nätverket. Standard: på när `conditions` inte
                skickas in, annars av.
    """
    app = Flask(__name__, static_folder=None)
    default_conditions = Conditions() if conditions is None else None
    check_conditions = conditions or default_conditions.check
    if lan is not None:
        check_lan = lan
    elif default_conditions is not None:
        check_lan = default_conditions.check_lan
    else:
        check_lan = lambda _addr: NOT_OK  # noqa: E731
    if auth is not None:
        login_state = auth
    elif default_conditions is not None:
        login_state = web_auth.Auth()
    else:
        login_state = web_auth.Auth(lambda: None)
    app.extensions["dagag_auth"] = login_state
    public_open = lan_public if lan_public is not None else default_conditions is not None
    if tunnel is not None:
        tunnel_client = tunnel
    elif conditions is None:
        tunnel_client = is_loopback_client
    else:
        tunnel_client = lambda _addr: False  # noqa: E731
    connect = db_connect or db.connect
    notify = on_state or (lambda state: hooks.on_state(state))  # slås upp vid anrop så att tester kan byta hooks
    # resultatet (OK/DEGRADED/FAILED) efter en uppladdning; tester som byter on_state får inget LED-skrivande av misstag
    notify_result = on_result or ((lambda overall: hooks.on_result(overall)) if on_state is None else (lambda overall: None))
    box_port = port if port is not None else config.bind_config()[1]
    static_root = static_dir or STATIC_DIR
    poser_root = poser_dir or POSER_DIR
    manual_root = MANUAL_DIR
    spel_root = spel_dir or SPEL_DIR
    gym_root = GYM_DIR
    spel_lock = threading.Lock()
    wall_fn = wall or (lambda: datetime.now().astimezone())

    store_tokens = tokens.TokenStore(clock=clock, on_change=notify)
    app.extensions["dagag_pc_tokens"] = store_tokens

    def dubar_path() -> Path:
        return dubar_dir if dubar_dir is not None else bundle.dubar_dir()

    def open_db() -> db.CountingConnection:
        conn = connect()
        db.init(conn)
        return conn

    # --- villkor och säkerhetshuvuden ---------------------------------------------

    @app.before_request
    def _conditions():
        remote = request.remote_addr or ""
        path, method = request.path, request.method
        if tunnel_client(remote):
            if tunnel_path_allowed(path, method):
                g.box, g.via = TUNNEL_BOX, "tunnel"  # bara /pc-routes läser g.box, och dom släpps aldrig in här
                return None
            reason = "via SSH-tunneln svarar bara manualen, Mycel, G.Y.M. och poseditorn"
        else:
            box = check_conditions(remote)
            if box.ok:  # direktkabel: allt öppet, ingen inloggning
                g.box, g.via = box, "cable"
                return None
            reason = box.reason
            if _under(path, LOGIN_PATHS):
                g.box, g.via = PUBLIC_BOX, "login"
                return None
            if public_open and lan_public_path(path, method):
                g.box, g.via = PUBLIC_BOX, "public"
                return None
            if _under(path, LAN_LOGIN_PREFIXES):
                lan_box = check_lan(remote)
                if not lan_box.ok:
                    reason = f"{reason}; nätverksläget: {lan_box.reason}"
                elif login_state.allowed(request.cookies.get(web_auth.COOKIE), remote):
                    g.box, g.via = lan_box, "lan"
                    return None
                elif method == "GET" and path in ("/pc", "/pc/", "/poser", "/poser/") and login_state.configured():
                    return redirect(f"/login?next={path}", code=302)
                else:
                    reason = f"{reason}; inte inloggad"
        # Orsaken loggas (journalctl -u dagag-web) men visas aldrig för klienten.
        logging.getLogger("dagag.web").warning("404 %s från %s: %s", path, request.remote_addr, reason)
        abort(404)

    @app.after_request
    def _headers(resp: Response):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        if request.path.startswith(("/pc/", "/poser/", "/manual/", "/spel/", "/gym/", "/meep/", "/uplink/")) or request.path in ("/pc", "/poser", "/manual", "/spel", "/gym", "/meep", "/uplink", "/login", "/logout"):
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    @app.errorhandler(HTTPException)
    def _http_error(exc: HTTPException):
        if exc.response is not None:  # abort(<Response>) från read_json
            return exc.response
        return _json_error((exc.name or "fel").lower(), exc.code or 500)

    def read_body(limit: int) -> bytes:
        """Läser kroppen med en gräns. För stor kropp ger 413 utan att resten läses."""
        if request.content_length is not None and request.content_length > limit:
            raise RequestEntityTooLarge()
        # Chunked-överföring har ingen Content-Length: läs högst limit+1 byte, och är det mer än limit blir det 413.
        request.max_content_length = limit + 1
        data = request.get_data(cache=False)
        if len(data) > limit:
            raise RequestEntityTooLarge()
        return data

    def read_json(limit: int) -> object:
        if request.mimetype != "application/json":
            abort(_json_error("Content-Type måste vara application/json", 400))
        try:
            return json.loads(read_body(limit).decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            abort(_json_error("kroppen är inte giltig JSON", 400))

    def settings() -> dict[str, int]:
        with closing(open_db()) as conn:
            return {"ttl": int(db.get_setting(conn, "pc_token_ttl_s")),
                    "max_kb": int(db.get_setting(conn, "pc_max_upload_kb")),
                    "interface": db.get_setting(conn, "interface")}

    # --- statiska filer -----------------------------------------------------------

    def static_file(name: str, root: Path | None = None):
        resp = send_from_directory(root or static_root, name, max_age=0)  # safe_join: inga sökvägar utanför katalogen
        if name.endswith((".html", ".js", ".css")):
            # Sidan och dess kod får aldrig visas från gammal cache efter en uppdatering.
            resp.headers["Cache-Control"] = "no-cache"
        else:
            resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp

    def page(root: Path | None = None, corner: str = "bl"):
        """index.html med hemlänken till startsidan (dagag/web/hub.py) inlagd före </body>."""
        target = (root or static_root) / "index.html"
        try:
            data = target.read_bytes()
        except OSError:
            abort(404)
        resp = make_response(hub.with_home_link(data, corner))
        resp.headers["Content-Type"] = "text/html; charset=utf-8"
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    # --- startsidan ---------------------------------------------------------------

    def hub_context() -> tuple[str, str | None]:
        """(via, Pins IP) för start- och spelsidan."""
        via = g.get("via", "")
        box_ip = g.box.box_ip if via in ("cable", "lan") else None
        if via == "public":  # nätverket: inloggad eller inte avgör vad som går att öppna
            remote = request.remote_addr or ""
            if login_state.allowed(request.cookies.get(web_auth.COOKIE), remote):
                via = "lan"
            lan_box = check_lan(remote)
            box_ip = lan_box.box_ip if lan_box.ok else None
        return via, box_ip

    def hub_response(html_text: str):
        resp = make_response(html_text)
        resp.headers["Content-Type"] = "text/html; charset=utf-8"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.get("/")
    def start_page():
        via, box_ip = hub_context()
        return hub_response(hub.render(via, box_ip=box_ip, login_configured=login_state.configured()))

    @app.get("/spelen")
    @app.get("/spelen/")
    def games_page():
        via, box_ip = hub_context()
        return hub_response(hub.render_games(via, box_ip=box_ip, login_configured=login_state.configured()))

    @app.get("/pc")
    @app.get("/pc/")
    def pc_index():
        return page(corner="tl")

    @app.get("/pc/static/<path:filename>")
    def pc_static(filename: str):
        return static_file(filename)

    @app.get("/pc/static/img/dagag-<name>.png")
    def pc_pose_image(name: str):
        """En pose som ändrats i poseditorn serveras från ändringen, annars från paketets fil."""
        png = overrides.png(name) if name in POSE_NAMES else None
        if png is None:
            return static_file(f"img/dagag-{name}.png")
        resp = make_response(png)
        resp.headers["Content-Type"] = "image/png"
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    # --- poseditorn ---------------------------------------------------------------

    # --- inloggning (nätverksläget) -----------------------------------------------

    @app.get("/login")
    @app.get("/login/")
    def login_page():
        return static_file("index.html", LOGIN_DIR)

    @app.post("/login")
    def login_post():
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        remote = request.remote_addr or ""
        if not check_lan(remote).ok:
            return jsonify({"ok": False, "reason": "lan"}), 403
        body = read_json(4096)
        if not isinstance(body, dict):
            return _json_error("fel format", 400)
        result, token = login_state.login(body.get("user"), body.get("password"), remote)
        log = logging.getLogger("dagag.web")
        if result != "ok" or token is None:
            log.warning("inloggning %s från %s", result, remote)
            status = {"rate": 429, "off": 503}.get(result, 401)
            return jsonify({"ok": False, "reason": result}), status
        log.info("inloggning ok från %s", remote)
        resp = jsonify({"ok": True})
        resp.set_cookie(web_auth.COOKIE, token, max_age=int(web_auth.SESSION_S), httponly=True,
                        samesite="Strict", path="/")
        return resp

    @app.get("/logout")
    @app.get("/logout/")
    def logout():
        # GET räcker: SameSite=Strict gör att en annan webbplats inte kan logga ut någon
        login_state.logout(request.cookies.get(web_auth.COOKIE))
        resp = redirect("/login", code=302)
        resp.delete_cookie(web_auth.COOKIE, path="/", samesite="Strict", httponly=True)
        return resp

    # --- manualen (samma villkor som allt annat: bara direktkabel) -------------------

    @app.get("/manual")
    @app.get("/manual/")
    def manual_index():
        return page(manual_root, corner="tl")  # nere har manualen sin statusrad

    # --- G.Y.M. (Grow Your Muscles), intervalltimern (samma villkor: bara direktkabel) ---
    # Sidan hänvisar till sina bilder relativt (evil.png, thumbsup.gif), så /gym skickas vidare till /gym/.

    @app.get("/gym")
    def gym_redirect():
        return redirect("/gym/", code=302)

    @app.get("/gym/")
    def gym_index():
        return page(gym_root)

    def activity_pulse(mode: str):
        # Pulsen från spelet eller G.Y.M.: lampan och micro:biten visar läget en stund (hooks.on_activity).
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        try:
            shown = hooks.on_activity(mode)
        except Exception:  # lampan får aldrig stoppa webben
            logging.getLogger("dagag.web").exception("kan inte visa %s på lampan", mode)
            shown = False
        return jsonify({"shown": bool(shown)})

    @app.post("/gym/active")
    def gym_active():
        return activity_pulse("gym")

    @app.post("/spel/active")
    def spel_active():
        return activity_pulse("game")

    @app.get("/gym/<path:filename>")
    def gym_static(filename: str):
        return static_file(filename, gym_root)

    # --- M.E.E.P. (piano för micro:bit) och U.P.L.I.N.K. (spel), som G.Y.M.: fristående sidor ------

    @app.get("/meep")
    def meep_redirect():
        return redirect("/meep/", code=302)

    @app.get("/meep/")
    def meep_index():
        return page(MEEP_DIR)

    @app.post("/meep/active")
    def meep_active():
        # M.E.E.P. är öppet: micro:biten går till musikläget en stund (förnyas var 5:e s av sidan)
        return activity_pulse("music")

    @app.post("/meep/note")
    def meep_note():
        """En ton till Pins micro:bit: {"hz": 0-20000}, 0 = tyst. Fältläget spelar den bara i musikläget."""
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        body = read_json(256)
        hz = body.get("hz") if isinstance(body, dict) else None
        if isinstance(hz, bool) or not isinstance(hz, int) or not 0 <= hz <= 20000:
            return _json_error("hz ska vara ett heltal 0-20000", 400)
        from dagag.field import notes  # liten modul utan tunga beroenden
        return jsonify({"sent": notes.send(hz)})

    @app.get("/meep/<path:filename>")
    def meep_static(filename: str):
        return static_file(filename, MEEP_DIR)

    @app.get("/uplink")
    def uplink_redirect():
        return redirect("/uplink/", code=302)

    @app.get("/uplink/")
    def uplink_index():
        return page(UPLINK_DIR)

    @app.get("/uplink/<path:filename>")
    def uplink_static(filename: str):
        return static_file(filename, UPLINK_DIR)

    # --- spelet Mycel (samma villkor: bara direktkabel) ------------------------------

    def spel_file() -> Path:
        return paths.DATA_DIR / "spel" / "highscore.json"

    def spel_read_best() -> dict | None:
        try:
            best = json.loads(spel_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if (isinstance(best, dict) and isinstance(best.get("levels"), int) and isinstance(best.get("score"), int)
                and isinstance(best.get("seed"), str) and isinstance(best.get("at"), str)):
            return best
        return None

    @app.get("/spel")
    @app.get("/spel/")
    def spel_index():
        return page(spel_root)

    @app.get("/spel/static/<path:filename>")
    def spel_static(filename: str):
        return static_file(filename, spel_root)

    @app.get("/spel/highscore")
    def spel_highscore_get():
        return jsonify({"best": spel_read_best()})

    @app.post("/spel/highscore")
    def spel_highscore_post():
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        body = read_json(SPEL_MAX_BYTES)
        if not isinstance(body, dict) or set(body) != {"levels", "score", "seed"}:
            return _json_error("kroppen måste vara {levels, score, seed}", 400)
        levels, score, seed = body["levels"], body["score"], body["seed"]
        if type(levels) is not int or not 0 <= levels <= 9999:
            return _json_error("levels måste vara ett heltal 0..9999", 400)
        if type(score) is not int or not 0 <= score <= 10_000_000:
            return _json_error("score måste vara ett heltal 0..10000000", 400)
        if not isinstance(seed, str) or not _SPEL_SEED_RE.fullmatch(seed):
            return _json_error("seed måste vara 1-24 tecken ur A-Z a-z 0-9 -", 400)
        with spel_lock:
            best = spel_read_best()
            if best is None or (score, levels) > (best["score"], best["levels"]):
                best = {"levels": levels, "score": score, "seed": seed, "at": wall_fn().isoformat(timespec="seconds")}
                try:
                    atomic.write_text(spel_file(), json.dumps(best))
                except OSError:
                    app.logger.exception("rekordet kunde inte sparas")
                    return _json_error("kunde inte spara rekordet", 500)
        return jsonify({"best": best})

    @app.get("/poser")
    @app.get("/poser/")
    def poser_index():
        return page(poser_root, corner="tr")

    @app.get("/poser/static/<path:filename>")
    def poser_static(filename: str):
        return static_file(filename, poser_root)

    @app.get("/poser/data")
    def poser_data():
        poses = []
        for n in POSE_NAMES:
            entry = {"name": n, "rle": overrides.current_rle(n), "original": overrides.original_rle(n),
                     "edited": overrides.is_edited(n)}
            layers = overrides.load_layers(n)
            if layers is not None:
                entry["layers"] = layers
            poses.append(entry)
        return jsonify({"palette": overrides.palette(), "w": overrides.build.W, "h": overrides.build.H,
                        "poses": poses})

    @app.post("/poser/save")
    def poser_save():
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        body = read_json(POSER_MAX_BYTES)
        if not isinstance(body, dict):
            return _json_error("kroppen måste vara ett objekt", 400)
        try:
            name = overrides.validate_name(body.get("name"))
            if body.get("reset") is True:
                overrides.reset(name)
                edited, action = False, "reset"
            else:
                edited, action = overrides.save(name, body.get("rle"), layers=body.get("layers")), "save"
        except ValueError as exc:
            return _json_error(str(exc), 400)
        except OSError:
            app.logger.exception("posen kunde inte sparas")
            return _json_error("kunde inte spara posen", 500)
        try:
            with closing(open_db()) as conn:
                db.audit(conn, "web", "poser." + action, {"name": name, "edited": edited})
        except Exception:  # loggen får inte stoppa en redan sparad pose
            app.logger.exception("kunde inte skriva audit-raden")
        return jsonify({"ok": True, "name": name, "edited": edited})

    # --- info ---------------------------------------------------------------------

    @app.get("/pc/info")
    def pc_info():
        ua = request.headers.get("User-Agent", "")
        return jsonify({
            "lang": _detect_lang(request.headers.get("Accept-Language", "")),
            "os": _detect_os(ua),
            "browser": _detect_browser(ua),
            "box_ip": g.box.box_ip,
            "client_ip": request.remote_addr,
            "link": {"speed_mbps": g.box.speed_mbps, "duplex": g.box.duplex},
            "dubar_version": bundle.dubar_version(dubar_path()),
            "fixar": bundle.fixar_available("windows", dubar_path()),
            "version": __version__,
        })

    # --- godkännandet ---------------------------------------------------------------

    @app.post("/pc/start")
    def pc_start():
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        try:
            params = launcher.parse_request(read_json(START_MAX_BYTES))
        except ValueError as exc:
            return _json_error(str(exc), 400)
        if params.fixar and not bundle.fixar_available(params.os, dubar_path()):
            params = replace(params, fixar=False)  # F.I.X.A.R. saknas på lådan: D.U.B.A.R. fungerar som vanligt, utan fixerbjudande
        cfg = settings()
        tok = store_tokens.create(params, cfg["ttl"])
        with closing(open_db()) as conn:
            db.audit(conn, "web", "pc.start", {"os": params.os, "symptoms": list(params.symptoms),
                                               "start": params.start, "lang": params.lang, "fixar": params.fixar})
        body: dict = {"token": tok.value, "os": params.os, "expires_in": cfg["ttl"], "fixar": params.fixar}
        if params.os == "windows":
            body["download_url"] = f"/pc/start/{tok.value}/dagag-start.cmd"
        else:
            body["command"] = f"curl -fsS http://{g.box.box_ip}:{box_port}/pc/start/{tok.value}/dagag-start.sh | bash"
        return jsonify(body)

    def start_file(token: str, wanted_os: str):
        tok = store_tokens.get(token)
        if tok is None or (tok.params.os == "windows") != (wanted_os == "windows"):
            abort(404)
        try:
            if wanted_os == "windows":
                text = launcher.windows_cmd(tok.value, g.box.box_ip, box_port, tok.params, direct=g.via == "cable")
            else:
                text = launcher.unix_sh(tok.value, g.box.box_ip, box_port, tok.params, direct=g.via == "cable")
        except ValueError:  # något som inte är giltigt får aldrig skrivas in i en fil
            abort(404)
        return text

    @app.get("/pc/start/<token>/dagag-start.cmd")
    def pc_start_cmd(token: str):
        text = start_file(token, "windows")
        resp = make_response(text.encode("utf-8"))
        resp.headers["Content-Type"] = "application/octet-stream"
        resp.headers["Content-Disposition"] = 'attachment; filename="dagag-start.cmd"'
        return resp

    @app.get("/pc/start/<token>/dagag-start.sh")
    def pc_start_sh(token: str):
        text = start_file(token, "unix")
        resp = make_response(text.encode("utf-8"))
        resp.headers["Content-Type"] = "text/x-shellscript; charset=utf-8"
        return resp

    @app.get("/pc/bundle/<name>")
    def pc_bundle(name: str):
        if not name.endswith(".zip"):
            abort(404)
        tok = store_tokens.mark_running(name[: -len(".zip")])
        if tok is None:
            abort(404)
        try:
            data = bundle.build(tok.params.os, dubar_path())
        except bundle.BundleError as exc:
            return _json_error(str(exc), 503)
        resp = make_response(data)
        resp.headers["Content-Type"] = "application/zip"
        resp.headers["Content-Disposition"] = 'attachment; filename="dagag-dubar.zip"'
        return resp

    @app.get("/pc/status")
    def pc_status():
        state, run_id = store_tokens.status(request.args.get("token", ""))
        return jsonify({"state": state, "run_id": run_id})

    # --- uppladdning -----------------------------------------------------------------

    @app.post("/pc/upload")
    def pc_upload():
        tok = store_tokens.claim_upload(request.headers.get("X-Dagag-Token", ""))
        if tok is None:
            return _json_error("ogiltig eller använd token", 403)
        try:
            cfg = settings()
            data = read_json(cfg["max_kb"] * 1024)
            if not isinstance(data, dict) or not isinstance(data.get("results"), dict):
                raise validate.ValidationError("kroppen måste vara {\"results\": {...}, \"summary\": \"...\"}")
            summary = data.get("summary", "")
            if not isinstance(summary, str):
                raise validate.ValidationError("summary måste vara en sträng")
            try:
                schema = validate.load_schema(dubar_path())
            except validate.SchemaMissing as exc:
                store_tokens.release(tok.value)
                return _json_error(str(exc), 503)
            results = validate.validate_and_sanitize(data["results"], schema)
            with closing(open_db()) as conn:
                run_id = store.save_upload(conn, results, summary, client_ip=request.remote_addr or "",
                                           box_ip=g.box.box_ip,
                                           link={"speed_mbps": g.box.speed_mbps, "duplex": g.box.duplex},
                                           interface=cfg["interface"], fixar_offered=tok.params.fixar,
                                           wall=wall_fn)
        except validate.ValidationError as exc:
            store_tokens.release(tok.value)
            return _json_error(str(exc), 400)
        except BaseException as exc:  # 413, 400 från read_json och oväntade fel: token kan användas igen
            store_tokens.release(tok.value)
            if isinstance(exc, HTTPException):
                raise
            app.logger.exception("uppladdningen kunde inte sparas")
            return _json_error("kunde inte spara körningen", 500)
        store_tokens.finish(tok.value, run_id, request.remote_addr or "")
        notify_result(store.map_overall(results.get("overall", "")))
        return jsonify({"run_id": run_id})

    # --- körningar --------------------------------------------------------------------

    def readable_run(run_id: int) -> dict:
        with closing(open_db()) as conn:
            run = retention.get_run(conn, run_id)
        if not store.can_read(run, request.remote_addr or ""):
            abort(404)
        return run  # type: ignore[return-value]

    def attachment(data: bytes, mimetype: str, filename: str) -> Response:
        resp = make_response(data)
        resp.headers["Content-Type"] = mimetype
        resp.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
        return resp

    @app.get("/pc/runs/<int:run_id>.json")
    def pc_run(run_id: int):
        return jsonify(store.run_view(readable_run(run_id)))

    @app.get("/pc/runs/<int:run_id>/sammanfattning.txt")
    def pc_run_summary(run_id: int):
        text = store.render_pc_txt(readable_run(run_id))
        return attachment(text.encode("utf-8"), "text/plain; charset=utf-8", "sammanfattning.txt")

    @app.get("/pc/runs/<int:run_id>/results.json")
    def pc_run_results(run_id: int):
        run = readable_run(run_id)
        text = json.dumps(run["pc"]["results"], ensure_ascii=False, indent=2) + "\n"
        return attachment(text.encode("utf-8"), "application/json; charset=utf-8", "results.json")

    # --- F.I.X.A.R. (CONTRACT.md 12b.9) -----------------------------------------------------
    # Pin lagrar och visar förslag som F.I.X.A.R. på datorn skickar, och vidarebefordrar ett ja/nej från webbsidan.
    # Pin skapar aldrig förslag och skickar aldrig kommandon: se dagag/pc/fixar.py.

    persist_lock = threading.Lock()

    def fixar_error(exc: fixar.FixarError) -> Response:
        return _json_error(exc.message, exc.status)

    def fixar_token() -> str:
        return request.headers.get("X-Dagag-Token", "")

    def persist_fixar(run_id: int, stored: dict, action: str, details: dict) -> None:
        """Sparar i körningen och loggar i audit (aldrig kommandotext). Ett fel här stoppar inte samtalet med F.I.X.A.R."""
        try:
            with persist_lock, closing(open_db()) as conn:
                store.update_fixar(conn, run_id, stored)
                db.audit(conn, "web", action, details, run_id)
        except Exception:
            app.logger.exception("F.I.X.A.R.-resultatet kunde inte sparas")

    @app.post("/pc/fixar/propose")
    def pc_fixar_propose():
        body = read_json(fixar.PROPOSE_MAX_BYTES)
        try:
            fields = fixar.parse_proposal(body)
            store_tokens.fixar_op(fixar_token(), request.remote_addr or "",
                                  lambda session, now: session.propose(fields, now))
        except fixar.FixarError as exc:
            return fixar_error(exc)
        return jsonify({"ok": True, "nonce": fields["nonce"]})

    @app.get("/pc/fixar/answer")
    def pc_fixar_answer():
        nonce = request.args.get("nonce", "")
        try:
            if not fixar.NONCE_RE.fullmatch(nonce):
                raise fixar.FixarError(400, "nonce måste vara 32 små hexadecimala tecken")
            answer = store_tokens.fixar_op(fixar_token(), request.remote_addr or "",
                                           lambda session, now: session.answer_of(nonce, now), read_only=True)
        except fixar.FixarError as exc:
            return fixar_error(exc)
        return jsonify({"answer": answer, "nonce": nonce})

    @app.post("/pc/fixar/log")
    def pc_fixar_log():
        body = read_json(fixar.LOG_MAX_BYTES)
        client, token = request.remote_addr or "", fixar_token()
        kind = body.get("type") if isinstance(body, dict) else None
        try:
            if kind == "result":
                fields = fixar.parse_result(body)

                def record(session, now):
                    p = session.record_result(fields, now)
                    return session.run_id, session.stored(now), p.fix_id

                run_id, stored, fix_id = store_tokens.fixar_op(token, client, record)
                persist_fixar(run_id, stored, "pc.fixar.result", {"fix_id": fix_id, "result": fields["result"]})
            elif kind == "final":
                log = fixar.parse_final(body)
                run_id, stored = store_tokens.fixar_finish(token, client, log)
                persist_fixar(run_id, stored, "pc.fixar.final",
                              {"items": len(log["items"]), "exit_code": log["exit_code"]})
            elif kind == "status":
                stage, text = fixar.parse_status(body)
                closed = store_tokens.fixar_status(token, client, stage, text)
                if closed:  # nothing_to_fix: körningen får sin (tomma) slutlogg
                    persist_fixar(closed[0], closed[1], "pc.fixar.final", {"items": 0, "nothing_to_fix": True})
            else:
                raise fixar.FixarError(400, "type måste vara result, final eller status")
        except fixar.FixarError as exc:
            return fixar_error(exc)
        return jsonify({"ok": True})

    @app.post("/pc/fixar/decide")
    def pc_fixar_decide():
        """Webbsidan på datorn svarar Ja eller Nej. Det här är den enda vägen till ett ja."""
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        body = read_json(fixar.DECIDE_MAX_BYTES)
        try:
            nonce, answer = fixar.parse_decide(body)

            def decide(session, now):
                p = session.decide(nonce, answer, now)
                return session.run_id, p.fix_id, p.risk

            run_id, fix_id, risk = store_tokens.fixar_op(fixar_token(), request.remote_addr or "", decide)
        except fixar.FixarError as exc:
            return fixar_error(exc)
        try:
            with closing(open_db()) as conn:
                db.audit(conn, "web", "pc.fixar.decide", {"fix_id": fix_id, "risk": risk, "answer": answer}, run_id)
        except Exception:
            app.logger.exception("audit-raden för F.I.X.A.R.-svaret kunde inte skrivas")
        return jsonify({"nonce": nonce, "answer": answer})

    @app.get("/pc/fixar/status")
    def pc_fixar_status():
        """Webbsidans läge: förslagen med kommando, svar och resultat. Samma token och samma klientadress som uppladdningen."""
        token = request.args.get("token", "")
        try:
            view = store_tokens.fixar_op(token, request.remote_addr or "",
                                         lambda session, now: {**session.view(now), "run_id": session.run_id},
                                         read_only=True)
        except fixar.FixarError:
            abort(404)
        state, _ = store_tokens.status(token)
        return jsonify({"state": state, **view})

    # --- telefonläget (CONTRACT.md 12c) -------------------------------------------------------------
    # Pin kör D.U.B.A.R.:s skrivskyddade telefonkoll själv. Samma villkor som allt annat (before_request ovan).
    # API:t visar aldrig serienummer, udid eller telefonens namn: bara löpnumret ("phone 1") och tillståndet.

    def save_phone(results: dict, client_ip: str, box_ip: str | None) -> int:
        cfg = settings()
        with closing(open_db()) as conn:
            run_id = store.save_upload(conn, results, store.phone_summary(results), client_ip=client_ip,
                                       box_ip=box_ip, link={"speed_mbps": None, "duplex": None},
                                       interface=cfg["interface"], wall=wall_fn, run_type="phone")
            db.audit(conn, "web", "phone.check", {"anonymized": bool(results.get("anonymized")),
                                                   "overall": results.get("overall")}, run_id)
        return run_id

    phone = PhoneService(dubar_dir=dubar_path, save=save_phone, notify=notify, notify_result=notify_result, clock=clock)
    app.extensions["dagag_phone"] = phone

    @app.get("/pc/phone/status")
    def pc_phone_status():
        return jsonify(phone.status(request.remote_addr or ""))

    @app.post("/pc/phone/check")
    def pc_phone_check():
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        body = read_json(PHONE_MAX_BYTES)
        if (not isinstance(body, dict) or set(body) - {"lang", "anonymize"} or body.get("lang") not in ("sv", "en")
                or not isinstance(body.get("anonymize", False), bool)):
            return _json_error("kroppen måste vara {lang: sv|en, anonymize: true|false}", 400)
        try:
            phone.start_check(body["lang"], body.get("anonymize", False), request.remote_addr or "", g.box.box_ip)
        except Busy:
            return _json_error("en telefonkoll pågår redan", 409)
        except Unavailable as exc:
            return _json_error(str(exc), 503)
        return jsonify({"started": True}), 202

    @app.post("/pc/phone/pair")
    def pc_phone_pair():
        """Parar ihop en iPhone. Bara efter ett klick (X-Dagag: 1). Skriver en förtroendepost på båda sidor."""
        if request.headers.get("X-Dagag") != "1":
            return _json_error("saknar headern X-Dagag: 1", 403)
        body = read_json(PHONE_MAX_BYTES)
        if not isinstance(body, dict) or set(body) != {"index"}:
            return _json_error("kroppen måste vara {index}", 400)
        try:
            result = phone.pair(body["index"])
        except BadIndex as exc:
            return _json_error(str(exc), 400)
        except Busy:
            return _json_error("en telefonkoll pågår redan", 409)
        try:
            with closing(open_db()) as conn:
                db.audit(conn, "web", "phone.pair", {"index": body["index"], "paired": result["paired"]})
        except Exception:
            app.logger.exception("audit-raden för ihopparningen kunde inte skrivas")
        return jsonify(result)

    # --- datorer (historik per datornamn, samma åtkomstregel som körningarna) ---------------

    @app.get("/pc/datorer")
    @app.get("/pc/datorer/")
    def pc_computers_page():
        return page(corner="tl")

    @app.get("/pc/datorer.json")
    def pc_computers():
        with closing(open_db()) as conn:
            computers = store.list_computers(conn, request.remote_addr or "")
        return jsonify({"computers": computers})

    return app
