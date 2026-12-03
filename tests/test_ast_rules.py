"""Statisk genomsökning av dagag/ (CONTRACT.md sektion 16, AST-test). Körs även av `make lint`."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "dagag"
ROOT = PKG.parent

FORBIDDEN_CALLS = {("os", "system"), ("os", "popen")}
FORBIDDEN_NAMES = {"eval", "exec"}
PICKLE_MODULES = {"pickle", "cPickle", "_pickle"}


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def py_files():
    files = sorted(PKG.rglob("*.py"))
    assert files, "inga .py-filer hittades under dagag/"
    return files


def imported_modules(tree: ast.AST) -> set[str]:
    """Toppnivånamn på alla importerade moduler (import a.b -> a, from a.b import c -> a)."""
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods.add(node.module.split(".")[0])
    return mods


def forbidden_calls(tree: ast.AST) -> list[str]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in FORBIDDEN_NAMES:
                found.append(f.id)
            elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                if (f.value.id, f.attr) in FORBIDDEN_CALLS:
                    found.append(f"{f.value.id}.{f.attr}")
                if f.value.id in PICKLE_MODULES:
                    found.append(f"{f.value.id}.{f.attr}")
        elif isinstance(node, ast.ImportFrom) and node.module == "os":
            found.extend(f"os.{a.name}" for a in node.names if a.name in ("system", "popen"))
    return found


def shell_true_calls(tree: ast.AST) -> int:
    n = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg == "shell" and not (isinstance(kw.value, ast.Constant) and kw.value.value is False):
                    n += 1
    return n


def parsed():
    return [(p, ast.parse(p.read_text(encoding="utf-8"), filename=str(p))) for p in py_files()]


def test_subprocess_only_in_safe_exec():
    offenders = [rel(p) for p, t in parsed() if "subprocess" in imported_modules(t) and rel(p) != "dagag/core/safe_exec.py"]
    assert offenders == []


def test_socket_only_in_net():
    offenders = [rel(p) for p, t in parsed() if "socket" in imported_modules(t) and rel(p) != "dagag/core/net.py"]
    assert offenders == []


def test_flask_only_under_web():
    offenders = [rel(p) for p, t in parsed()
                 if "flask" in imported_modules(t) and not rel(p).startswith("dagag/web/")]
    assert offenders == []


def test_no_forbidden_calls():
    offenders = {rel(p): forbidden_calls(t) for p, t in parsed() if forbidden_calls(t)}
    assert offenders == {}


def test_no_pickle_import():
    offenders = [rel(p) for p, t in parsed() if imported_modules(t) & PICKLE_MODULES]
    assert offenders == []


def test_no_shell_true():
    offenders = {rel(p): shell_true_calls(t) for p, t in parsed() if shell_true_calls(t)}
    assert offenders == {}


def test_expected_modules_are_actually_scanned():
    names = {rel(p) for p in py_files()}
    assert {"dagag/core/safe_exec.py", "dagag/core/net.py", "dagag/cli/main.py"} <= names
    trees = dict((rel(p), t) for p, t in parsed())
    assert "subprocess" in imported_modules(trees["dagag/core/safe_exec.py"])
    assert "socket" in imported_modules(trees["dagag/core/net.py"])


# --- själva detektorerna måste fungera --------------------------------------------


@pytest.mark.parametrize("src,expected", [
    ("import subprocess", {"subprocess"}),
    ("from subprocess import run", {"subprocess"}),
    ("import os.path, socket as s", {"os", "socket"}),
    ("from flask.views import View", {"flask"}),
    ("from . import x", set()),
])
def test_import_detector(src, expected):
    assert imported_modules(ast.parse(src)) == expected


@pytest.mark.parametrize("src", [
    "os.system('ls')", "os.popen('ls')", "eval('1')", "exec('x=1')", "pickle.loads(b'')",
    "from os import system",
])
def test_call_detector_finds_bad_code(src):
    assert forbidden_calls(ast.parse(src))


def test_call_detector_ignores_safe_code():
    assert forbidden_calls(ast.parse("os.path.join('a'); ast.literal_eval('1'); self.exec_x()")) == []


@pytest.mark.parametrize("src,n", [
    ("subprocess.run(x, shell=True)", 1),
    ("subprocess.run(x, shell=flag)", 1),
    ("subprocess.run(x, shell=False)", 0),
    ("subprocess.run(x)", 0),
])
def test_shell_detector(src, n):
    assert shell_true_calls(ast.parse(src)) == n
