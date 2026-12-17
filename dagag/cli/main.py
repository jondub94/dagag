"""Dagags kommandorad (CONTRACT.md sektion 19).

Steg 2 innehåller `status`, `settings get|set`, `help`, `diagnose network`, `runs` och `purge`; steg 6 lägger till `web serve`.
Övriga kommandon kommer i senare steg. Modulerna för ett kommando importeras först när kommandot körs, så att
`dagag status` startar snabbt på en Pi 2. Flask importeras aldrig här.
"""

from __future__ import annotations

import argparse
import json
import sys

EXIT_OK, EXIT_FAILED, EXIT_DEGRADED, EXIT_USAGE = 0, 1, 2, 3


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):  # argparse avslutar annars med kod 2 (= DEGRADED hos oss)
        self.print_usage(sys.stderr)
        print(f"dagag: fel: {message}", file=sys.stderr)
        sys.exit(EXIT_USAGE)


def _global_flags(top: bool) -> argparse.ArgumentParser:
    """Flaggorna får stå både före och efter kommandot. Underkommandon använder
    SUPPRESS så att de inte skriver över ett värde som redan satts före kommandot."""
    default = False if top else argparse.SUPPRESS
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--json", action="store_true", default=default, help="maskinläsbar utskrift")
    p.add_argument("--no-mascot", action="store_true", default=default, help="visa inte kantarellen")
    return p


def build_parser() -> _Parser:
    parser = _Parser(prog="dagag", description="D.A.G.A.G. – Diagnostic And General Administration Grid",
                     parents=[_global_flags(top=True)])
    g = _global_flags(top=False)
    sub = parser.add_subparsers(dest="command", parser_class=_Parser)

    sub.add_parser("status", parents=[g], help="lådans läge, länk, adresser och senaste körning")

    s = sub.add_parser("settings", parents=[g], help="läs eller ändra inställningar")
    ssub = s.add_subparsers(dest="settings_command", parser_class=_Parser)
    sg = ssub.add_parser("get", parents=[g], help="visa en inställning (utan nyckel: alla)")
    sg.add_argument("key", nargs="?")
    ss = ssub.add_parser("set", parents=[g], help="ändra en inställning")
    ss.add_argument("key")
    ss.add_argument("value")

    d = sub.add_parser("diagnose", parents=[g], help="kör en diagnos och spara rapporten")
    dsub = d.add_subparsers(dest="diagnose_command", parser_class=_Parser)
    dn = dsub.add_parser("network", parents=[g], help="länk, DHCP, gateway, DNS, internet och switchport")
    dn.add_argument("--report", action="store_true", help="skriv rapporttexten till stdout")
    dn.add_argument("--format", choices=("txt", "csv"), default=None, help="format för rapporten på stdout")

    r = sub.add_parser("runs", parents=[g], help="sparade körningar")
    rsub = r.add_subparsers(dest="runs_command", parser_class=_Parser)
    rl = rsub.add_parser("list", parents=[g], help="lista senaste körningarna")
    rl.add_argument("--limit", type=int, default=20, help="max antal (standard 20)")
    rs = rsub.add_parser("show", parents=[g], help="visa en körning")
    rs.add_argument("id", type=int)

    pg = sub.add_parser("purge", parents=[g], help="radera körningar, rapporter och loggar")
    pgroup = pg.add_mutually_exclusive_group(required=True)
    pgroup.add_argument("--all", action="store_true", dest="purge_all", help="radera allt")
    pgroup.add_argument("--before", type=int, metavar="ID", help="radera körningar med lägre id")
    pg.add_argument("--yes", action="store_true", help="fråga inte om bekräftelse")

    w = sub.add_parser("web", parents=[g], help="webbservern (datorläget)")
    wsub = w.add_subparsers(dest="web_command", parser_class=_Parser)
    wsub.add_parser("serve", parents=[g], help="starta webbservern (värd/port från DAGAG_BIND_HOST/DAGAG_BIND_PORT)")
    wp = wsub.add_parser("password", parents=[g],
                         help="sätt lösenordet för poseditorn och datorläget via nätverket (kör med sudo)")
    wp.add_argument("--user", default=None, help="användarnamn (standard: behåll, annars admin)")

    f = sub.add_parser("field", parents=[g], help="fältläget (bevakar kabeln, visar status på lampan)")
    fsub = f.add_subparsers(dest="field_command", parser_class=_Parser)
    fsub.add_parser("watch", parents=[g], help="bevaka nätverkskabeln och köra diagnosen själv (används av systemd)")

    wl = sub.add_parser("welcome", parents=[g], help="välkomstskärm för SSH-inloggning")
    wc = wl.add_mutually_exclusive_group()
    wc.add_argument("--color", action="store_true", help="använd färg även när stdout inte är en terminal")
    wc.add_argument("--no-color", action="store_true", help="aldrig färg")

    h = sub.add_parser("help", parents=[g], help="visa hjälp")
    h.add_argument("topic", nargs="?")
    return parser


def _out(args, data, text: str) -> None:
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(text)


def _err(args, message: str, code: int = EXIT_USAGE) -> int:
    if args.json:
        print(json.dumps({"error": message}, ensure_ascii=False))
    else:
        print(f"dagag: {message}", file=sys.stderr)
    return code


def _mascot(args, situation: str) -> None:
    """Visar kantarellen om stdout är en TTY och inget stänger av den (sektion 13)."""
    if args.json or args.no_mascot or not sys.stdout.isatty():
        return
    from dagag.mascot import ansi, poses

    ansi.show(sys.stdout, poses.pose_for(situation), no_mascot=args.no_mascot, as_json=args.json)


def _open_db(args):
    """(conn, None) eller (None, exitkod)."""
    from dagag.core import db

    conn = None
    try:
        conn = db.connect()
        db.init(conn)
        return conn, None
    except Exception as exc:  # databasen kunde inte öppnas/skapas
        if conn is not None:
            conn.close()
        return None, _err(args, f"kan inte öppna databasen: {exc}")


# --- kommandon ------------------------------------------------------------------


def cmd_status(args) -> int:
    from dagag import status as status_mod

    data = status_mod.collect()
    _mascot(args, "status")
    _out(args, data, status_mod.render(data))
    status_mod.audit(data)
    return EXIT_OK


def cmd_settings(args) -> int:
    from dagag import config
    from dagag.core import db

    if args.settings_command not in ("get", "set"):
        return _err(args, "ange `settings get [nyckel]` eller `settings set <nyckel> <värde>`")
    try:
        conn = db.connect()
        db.init(conn)
    except Exception as exc:  # databasen kunde inte öppnas/skapas
        return _err(args, f"kan inte öppna databasen: {exc}")
    try:
        if args.settings_command == "get":
            if args.key:
                value = db.get_setting(conn, args.key)
                db.audit(conn, "cli", "settings.get", {"key": args.key})
                _out(args, {args.key: value}, value)
            else:
                values = db.all_settings(conn)
                db.audit(conn, "cli", "settings.get", {"key": "*"})
                width = max(len(k) for k in values)
                text = "\n".join(f"{k.ljust(width)}  {v}" for k, v in values.items())
                _out(args, values, text)
            return EXIT_OK
        value = db.set_setting(conn, args.key, args.value, source="cli")
        _out(args, {args.key: value}, f"{args.key} = {value}")
        return EXIT_OK
    except config.ConfigError as exc:
        return _err(args, str(exc))
    finally:
        conn.close()


_EXIT_FOR_OVERALL = {"OK": EXIT_OK, "FAILED": EXIT_FAILED, "DEGRADED": EXIT_DEGRADED}


def cmd_diagnose(args) -> int:
    if args.diagnose_command != "network":
        return _err(args, "ange `diagnose network`")
    from dagag import config
    from dagag.core import db
    from dagag.core.lock import LockBusy
    from dagag.diagnostics import session
    from dagag.reports import render

    conn, code = _open_db(args)
    if conn is None:
        return code
    try:
        try:
            settings = db.all_settings(conn)
        except config.ConfigError as exc:
            return _err(args, str(exc))
        try:
            result, save_error = session.run_and_save(conn, settings)
        except LockBusy:
            return _err(args, "diagnos pågår")
        summary = result["summary"]
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.report or args.format:
            text = render.render_csv(result) if args.format == "csv" else render.render_txt(result)
            print(text, end="")
        else:
            from dagag.mascot import poses

            _mascot(args, poses.situation_for_overall(summary["overall"], summary["root_cause"]))
            print(render.render_cli(result))
            if result["run_id"] is not None:
                print(f"\nSparad som körning #{result['run_id']:06d}")
        if save_error:
            print(f"dagag: varning: kunde inte spara körningen: {save_error}", file=sys.stderr)
        return _EXIT_FOR_OVERALL[summary["overall"]]
    finally:
        conn.close()


def _run_time(run: dict) -> str:
    from datetime import datetime

    try:
        when = datetime.fromisoformat(run["started_at"]).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        when = "(okänt)"
    return when if run["clock_synced"] else when + " (klocka ej synkad)"


def cmd_runs(args) -> int:
    from dagag.core import db
    from dagag.reports import render, retention
    from dagag.sanitize import clean

    if args.runs_command not in ("list", "show"):
        return _err(args, "ange `runs list` eller `runs show <id>`")
    conn, code = _open_db(args)
    if conn is None:
        return code
    try:
        if args.runs_command == "list":
            if not 1 <= args.limit <= 1000:
                return _err(args, "--limit måste vara 1–1000")
            runs = retention.list_runs(conn, args.limit)
            db.audit(conn, "cli", "runs.list", {"limit": args.limit})
            if not runs:
                _out(args, [], "Inga körningar sparade.")
                return EXIT_OK
            rows = [(f"#{r['id']:06d}", _run_time(r), clean(r["type"], 16), clean(r["overall"], 16),
                     clean(r["root_cause"], 32) or "-", clean(r["target"], 64)) for r in runs]
            widths = [max(len(row[i]) for row in rows) for i in range(5)]
            lines = ["  ".join(row[i].ljust(widths[i]) for i in range(5)).rstrip() + (f"  {row[5]}" if row[5] else "")
                     for row in rows]
            _out(args, runs, "\n".join(lines))
            return EXIT_OK
        result = retention.get_run(conn, args.id)
        if result is None:
            return _err(args, f"körning #{args.id} finns inte")
        db.audit(conn, "cli", "runs.show", {"id": args.id}, run_id=args.id)
        _out(args, result, render.render_txt(result).rstrip("\n"))
        return EXIT_OK
    finally:
        conn.close()


def _confirm(prompt: str) -> bool:
    try:
        return input(prompt).strip().lower() in ("j", "ja", "y", "yes")
    except EOFError:
        return False


def cmd_purge(args) -> int:
    from dagag.reports import retention

    if args.before is not None and args.before < 1:
        return _err(args, "--before måste vara ett id (1 eller högre)")
    if not args.yes:
        if not sys.stdin.isatty():
            return _err(args, "purge kräver --yes när ingen terminal finns")
        what = "ALLA körningar, rapporter och loggar" if args.purge_all else f"körningar med id lägre än {args.before}"
        if not _confirm(f"Radera {what}? Det går inte att ångra. [j/N] "):
            print("Avbrutet, inget raderades.", file=sys.stderr)
            return EXIT_USAGE
    conn, code = _open_db(args)
    if conn is None:
        return code
    try:
        res = retention.purge(conn, all_runs=args.purge_all, before=args.before)
    except Exception as exc:
        return _err(args, f"rensningen misslyckades: {exc}")
    finally:
        conn.close()
    _mascot(args, "purge_done")
    _out(args, res, f"Rensat: {res['runs']} körningar, {res['files']} rapportfiler, {res['audit']} loggrader.")
    return EXIT_OK


HELP_TEXT = """\
D.A.G.A.G. – Diagnostic And General Administration Grid

Kommandon:
  dagag status                      lådans läge, länk, adresser och senaste körning
  dagag diagnose network [--report] [--format txt|csv]
                                    diagnos av uttaget; sparar körning och rapport
  dagag runs list [--limit N]       senaste körningarna
  dagag runs show <id>              en körning som TXT-rapport
  dagag purge (--all | --before <id>) [--yes]
                                    radera körningar, rapporter och loggar
  dagag web serve                   webbservern för datorläget (värd/port från DAGAG_BIND_HOST/_PORT,
                                    standard 0.0.0.0:8080); kräver pip install flask waitress
  sudo dagag web password [--user namn]
                                    lösenord för poseditorn och datorläget när Pin sitter i ett nätverk
  dagag field watch                 fältläget: bevakar kabeln, kör diagnosen själv och visar status på ACT-lampan
                                    och en valfri micro:bit (används av systemd, `dagag-field.service`)
  dagag settings get [nyckel]       visa inställningar
  dagag settings set <nyckel> <v>   ändra en inställning (se `dagag help settings`)
  dagag welcome [--color|--no-color]
                                    välkomstskärmen som visas vid SSH-inloggning
  dagag help [ämne]                 den här texten

Globala flaggor:
  --json        maskinläsbar utskrift
  --no-mascot   visa inte kantarellen

Exitkoder: 0 OK, 1 fel hittade, 2 varningar, 3 användningsfel/konfigfel.
"""


def cmd_web(args) -> int:
    from dagag import config

    if args.web_command == "password":
        return _web_password(args)
    if args.web_command != "serve":
        return _err(args, "använd: dagag web serve | dagag web password")
    try:
        host, port = config.bind_config()
    except config.ConfigError as exc:
        return _err(args, f"ogiltig webbkonfiguration: {exc}")
    try:
        from dagag.web import server
    except ImportError as exc:  # flask/waitress ligger i extras `web`
        return _err(args, f"webben kräver flask och waitress ({exc}); installera med: pip install flask waitress")
    server.serve(host, port)
    return EXIT_OK


def _web_password(args, prompt=None, env_file: str | None = None) -> int:
    """Frågar efter lösenordet två gånger och skriver scrypt-hashen till dagag.env."""
    import getpass
    import os

    from dagag.web import auth

    path = env_file or os.environ.get("DAGAG_ENV_FILE") or auth.ENV_FILE
    ask = prompt or getpass.getpass
    first = ask("Nytt lösenord: ")
    if len(first) < auth.MIN_PASSWORD_LEN:
        return _err(args, f"lösenordet måste ha minst {auth.MIN_PASSWORD_LEN} tecken")
    if ask("Samma lösenord igen: ") != first:
        return _err(args, "lösenorden var inte lika")
    values = {"DAGAG_ADMIN_PASSWORD_HASH": auth.hash_password(first)}
    if args.user:
        user = args.user.strip()
        if not user or not user.replace("-", "").replace("_", "").isalnum():
            return _err(args, "användarnamnet får bara ha bokstäver, siffror, - och _")
        values["DAGAG_ADMIN_USER"] = user
    try:
        auth.set_env_values(path, values)
    except PermissionError:
        return _err(args, f"kan inte skriva {path}; kör med sudo")
    except (OSError, ValueError) as exc:
        return _err(args, f"kunde inte spara lösenordet: {exc}")
    if args.json:
        print(json.dumps({"ok": True, "env_file": path}, ensure_ascii=False))
    else:
        print(f"Lösenordet är sparat i {path}.")
        print("Starta om webben så att det börjar gälla: sudo systemctl restart dagag-web")
    return EXIT_OK


def cmd_field(args) -> int:
    if args.field_command != "watch":
        return _err(args, "använd: dagag field watch")
    from dagag.field import watch

    return watch.main()


def cmd_welcome(args) -> int:
    """Välkomstskärmen. Hela skärmen är fail-soft: den ger alltid exitkod 0 och aldrig en traceback."""
    try:
        from dagag import welcome

        data = welcome.collect()
        color = args.color or (not args.no_color and sys.stdout.isatty())
        _out(args, data, welcome.render(data, color=color))
    except Exception:
        pass
    return EXIT_OK


def cmd_help(args) -> int:
    if args.topic == "settings":
        from dagag import config

        lines = ["Inställningar (ändras med `dagag settings set <nyckel> <värde>`):", ""]
        width = max(len(k) for k in config.SETTINGS)
        for key, s in config.SETTINGS.items():
            note = "" if s.user_settable else " (sätts av D.A.G.A.G.)"
            lines.append(f"  {key.ljust(width)}  standard {s.default:<16} {s.help}{note}")
        text = "\n".join(lines)
        _out(args, {k: {"default": s.default, "help": s.help} for k, s in config.SETTINGS.items()}, text)
        return EXIT_OK
    if args.topic and args.topic not in ("status", "help"):
        return _err(args, f"okänt hjälpämne: {args.topic}")
    _mascot(args, "help")
    _out(args, {"help": HELP_TEXT}, HELP_TEXT)
    return EXIT_OK


COMMANDS = {"status": cmd_status, "settings": cmd_settings, "help": cmd_help,
            "diagnose": cmd_diagnose, "runs": cmd_runs, "purge": cmd_purge, "web": cmd_web,
            "field": cmd_field, "welcome": cmd_welcome}


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        args.command, args.topic = "help", None
    return COMMANDS[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
