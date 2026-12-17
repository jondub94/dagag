"""`dagag web password` och skrivningen till dagag.env."""

from __future__ import annotations

import argparse
import stat

import pytest

from dagag.cli import main as cli
from dagag.web import auth as web_auth


def args(**kw):
    return argparse.Namespace(json=False, user=kw.get("user"))


def answers(*values):
    it = iter(values)
    return lambda _prompt: next(it)


def read_env(path):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            out[k] = v
    return out


def test_password_written_quoted_and_other_lines_kept(tmp_path, capsys):
    env = tmp_path / "dagag.env"
    env.write_text("# kommentar\nDAGAG_SECRET_KEY=abc\nDAGAG_ADMIN_PASSWORD_HASH=scrypt:BYT-UT\nDAGAG_BIND_PORT=8080\n")
    env.chmod(0o640)
    rc = cli._web_password(args(), prompt=answers("hemligt123", "hemligt123"), env_file=str(env))
    assert rc == cli.EXIT_OK
    text = env.read_text()
    assert text.startswith("# kommentar\nDAGAG_SECRET_KEY=abc\n") and "DAGAG_BIND_PORT=8080" in text
    value = read_env(env)["DAGAG_ADMIN_PASSWORD_HASH"]
    assert value.startswith("'scrypt:") and value.endswith("'")
    assert stat.S_IMODE(env.stat().st_mode) == 0o640
    creds = web_auth.credentials_from_env({"DAGAG_ADMIN_PASSWORD_HASH": value})  # systemd tar bort citattecknen
    assert creds is not None
    auth = web_auth.Auth(lambda: creds)
    assert auth.login("admin", "hemligt123", "10.0.0.1")[0] == "ok"
    assert "restart dagag-web" in capsys.readouterr().out


def test_password_appended_when_missing_and_user_set(tmp_path):
    env = tmp_path / "dagag.env"
    env.write_text("DAGAG_SECRET_KEY=abc\n")
    assert cli._web_password(args(user="jonte"), prompt=answers("ettlösen1", "ettlösen1"), env_file=str(env)) == 0
    values = read_env(env)
    assert values["DAGAG_ADMIN_USER"] == "'jonte'" and values["DAGAG_ADMIN_PASSWORD_HASH"].startswith("'scrypt:")


@pytest.mark.parametrize("first,second", [("kort", "kort"), ("hemligt123", "annat12345")])
def test_password_rejected(tmp_path, first, second):
    env = tmp_path / "dagag.env"
    env.write_text("DAGAG_SECRET_KEY=abc\n")
    assert cli._web_password(args(), prompt=answers(first, second), env_file=str(env)) == cli.EXIT_USAGE
    assert env.read_text() == "DAGAG_SECRET_KEY=abc\n"


def test_bad_user_rejected(tmp_path):
    env = tmp_path / "dagag.env"
    env.write_text("")
    assert cli._web_password(args(user="a b'c"), prompt=answers("hemligt123", "hemligt123"),
                             env_file=str(env)) == cli.EXIT_USAGE


def test_set_env_values_refuses_quotes_and_newlines(tmp_path):
    with pytest.raises(ValueError):
        web_auth.set_env_values(tmp_path / "x.env", {"A": "it's"})
    with pytest.raises(ValueError):
        web_auth.set_env_values(tmp_path / "x.env", {"A": "rad\nrad"})


def test_cli_parser_knows_password():
    parsed = cli.build_parser().parse_args(["web", "password", "--user", "admin"])
    assert parsed.web_command == "password" and parsed.user == "admin"
