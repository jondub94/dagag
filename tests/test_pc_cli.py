import sys

from dagag import config
from dagag.cli import main as cli


def test_help_lists_web_serve(capsys):
    assert cli.main(["help"]) == 0
    assert "dagag web serve" in capsys.readouterr().out


def test_web_serve_uses_env_host_and_port(monkeypatch):
    from dagag.web import server

    calls = []
    monkeypatch.setattr(server, "serve", lambda host, port, threads=2: calls.append((host, port, threads)))
    monkeypatch.delenv("DAGAG_BIND_HOST", raising=False)
    monkeypatch.delenv("DAGAG_BIND_PORT", raising=False)
    assert cli.main(["web", "serve"]) == 0
    monkeypatch.setenv("DAGAG_BIND_HOST", "127.0.0.1")
    monkeypatch.setenv("DAGAG_BIND_PORT", "9090")
    assert cli.main(["web", "serve"]) == 0
    assert calls == [("0.0.0.0", 8080, 2), ("127.0.0.1", 9090, 2)]


def test_web_serve_bad_env_is_usage_error(monkeypatch, capsys):
    monkeypatch.setenv("DAGAG_BIND_PORT", "99999")
    assert cli.main(["web", "serve"]) == 3
    assert "webbkonfiguration" in capsys.readouterr().err


def test_web_without_subcommand_is_usage_error(capsys):
    assert cli.main(["web"]) == 3


def test_web_serve_without_flask_gives_clear_error(monkeypatch, capsys):
    import dagag.web

    monkeypatch.delitem(sys.modules, "dagag.web.server", raising=False)
    monkeypatch.delattr(dagag.web, "server", raising=False)  # annars hittar `from dagag.web import server` modulen ändå
    monkeypatch.setitem(sys.modules, "waitress", None)  # import waitress -> ImportError
    assert cli.main(["web", "serve"]) == 3
    assert "pip install flask waitress" in capsys.readouterr().err


def test_bind_config_defaults_and_validation():
    assert config.bind_config({}) == ("0.0.0.0", 8080)
    assert config.bind_config({"DAGAG_BIND_HOST": "169.254.1.2", "DAGAG_BIND_PORT": "80"}) == ("169.254.1.2", 80)
    for bad in ({"DAGAG_BIND_HOST": "dagag.local"}, {"DAGAG_BIND_PORT": "0"}, {"DAGAG_BIND_PORT": "x"}):
        try:
            config.bind_config(bad)
        except config.ConfigError:
            pass
        else:
            raise AssertionError(bad)
