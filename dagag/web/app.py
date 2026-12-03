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
from datetime import datetime
from pathlib import Path
from typing import Callable

from flask import Flask, Response, abort, g, jsonify, make_response, request, send_from_directory
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from dagag import __version__, config, paths
from dagag.core import atomic, db
from dagag.mascot import overrides
from dagag.mascot.poses import POSE_NAMES
from dagag.pc import bundle, hooks, launcher, store, tokens, validate
from dagag.pc.conditions import BoxState, Conditions
from dagag.reports import retention

STATIC_DIR = Path(__file__).resolve().parent / "static" / "pc"
POSER_DIR = Path(__file__).resolve().parent / "static" / "poser"
MANUAL_DIR = Path(__file__).resolve().parent / "static" / "manual"
SPEL_DIR = Path(__file__).resolve().parent / "static" / "spel"
SPEL_MAX_BYTES = 1024
_SPEL_SEED_RE = re.compile(r"[A-Za-z0-9-]{1,24}")
START_MAX_BYTES = 4096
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
               on_result: Callable[[str], None] | None = None) -> Flask:
    """Bygger appen. Allt som tester vill styra går att skicka in; utan argument används riktiga värden.

    conditions: funktion (klientadress) -> BoxState. Standard: `Conditions().check` (12b.2).
    dubar_dir:  katalog med DUBAR (standard `paths.DUBAR_DIR`).
    static_dir: katalogen med datorlägets sidor (standard dagag/web/static/pc).
    poser_dir:  katalogen med poseditorn (standard dagag/web/static/poser).
    spel_dir:   katalogen med spelet Mycel (standard dagag/web/static/spel).
    port:       porten som skrivs in i startfilerna (standard DAGAG_BIND_PORT, annars 8080).
    """
    app = Flask(__name__, static_folder=None)
    check_conditions = conditions or Conditions().check
    connect = db_connect or db.connect
    notify = on_state or (lambda state: hooks.on_state(state))  # slås upp vid anrop så att tester kan byta hooks
    # resultatet (OK/DEGRADED/FAILED) efter en uppladdning; tester som byter on_state får inget LED-skrivande av misstag
    notify_result = on_result or ((lambda overall: hooks.on_result(overall)) if on_state is None else (lambda overall: None))
    box_port = port if port is not None else config.bind_config()[1]
    static_root = static_dir or STATIC_DIR
    poser_root = poser_dir or POSER_DIR
    manual_root = MANUAL_DIR
    spel_root = spel_dir or SPEL_DIR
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
        box = check_conditions(request.remote_addr or "")
        if not box.ok:
            # Orsaken loggas (journalctl -u dagag-web) men visas aldrig för klienten.
            logging.getLogger("dagag.web").warning("404 %s från %s: %s", request.path,
                                                   request.remote_addr, box.reason)
            abort(404)
        g.box = box

    @app.after_request
    def _headers(resp: Response):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        if request.path.startswith(("/pc/", "/poser/", "/manual/", "/spel/")) or request.path in ("/pc", "/poser", "/manual", "/spel"):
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

    @app.get("/pc")
    @app.get("/pc/")
    def pc_index():
        return static_file("index.html")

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

    # --- manualen (samma villkor som allt annat: bara direktkabel) -------------------

    @app.get("/manual")
    @app.get("/manual/")
    def manual_index():
        return static_file("index.html", manual_root)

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
        return static_file("index.html", spel_root)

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
        return static_file("index.html", poser_root)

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
        cfg = settings()
        tok = store_tokens.create(params, cfg["ttl"])
        with closing(open_db()) as conn:
            db.audit(conn, "web", "pc.start", {"os": params.os, "symptoms": list(params.symptoms),
                                               "start": params.start, "lang": params.lang})
        body: dict = {"token": tok.value, "os": params.os, "expires_in": cfg["ttl"]}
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
                text = launcher.windows_cmd(tok.value, g.box.box_ip, box_port, tok.params)
            else:
                text = launcher.unix_sh(tok.value, g.box.box_ip, box_port, tok.params)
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
                                           interface=cfg["interface"], wall=wall_fn)
        except validate.ValidationError as exc:
            store_tokens.release(tok.value)
            return _json_error(str(exc), 400)
        except BaseException as exc:  # 413, 400 från read_json och oväntade fel: token kan användas igen
            store_tokens.release(tok.value)
            if isinstance(exc, HTTPException):
                raise
            app.logger.exception("uppladdningen kunde inte sparas")
            return _json_error("kunde inte spara körningen", 500)
        store_tokens.finish(tok.value, run_id)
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

    return app
