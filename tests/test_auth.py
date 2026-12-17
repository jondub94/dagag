"""dagag/web/auth.py: lösenord, sessioner, rate limit."""

from __future__ import annotations

import pytest

from dagag.web import auth as web_auth
from tests.fakes import FakeClock


def creds(user="admin", pw_hash="scrypt:x$y$z"):
    return lambda: web_auth.Credentials(user, pw_hash)


def make(clock=None, check=lambda h, p: p == "rätt", **kw):
    return web_auth.Auth(creds(**kw), clock=clock or FakeClock(), check=check)


@pytest.mark.parametrize("env,ok", [
    ({}, False),
    ({"DAGAG_ADMIN_PASSWORD_HASH": "scrypt:BYT-UT"}, False),
    ({"DAGAG_ADMIN_PASSWORD_HASH": "pbkdf2:sha256$a$b"}, False),
    ({"DAGAG_ADMIN_PASSWORD_HASH": "scrypt:32768:8:1"}, False),
    ({"DAGAG_ADMIN_PASSWORD_HASH": "scrypt:32768:8:1$salt$hash"}, True),
])
def test_credentials_from_env(env, ok):
    assert (web_auth.credentials_from_env(env) is not None) is ok


def test_credentials_user_default_and_override():
    env = {"DAGAG_ADMIN_PASSWORD_HASH": "scrypt:1:8:1$s$h"}
    assert web_auth.credentials_from_env(env).user == "admin"
    assert web_auth.credentials_from_env({**env, "DAGAG_ADMIN_USER": " jonte "}).user == "jonte"


def test_real_scrypt_roundtrip():
    pw_hash = web_auth.hash_password("ett långt lösenord")
    assert pw_hash.startswith("scrypt:") and pw_hash.count("$") == 2
    assert web_auth.credentials_from_env({"DAGAG_ADMIN_PASSWORD_HASH": pw_hash}) is not None
    auth = web_auth.Auth(creds(pw_hash=pw_hash), clock=FakeClock())
    assert auth.login("admin", "ett långt lösenord", "10.0.0.1")[0] == "ok"
    assert auth.login("admin", "fel", "10.0.0.2")[0] == "wrong"


def test_dummy_hash_is_checked_for_wrong_user():
    seen = []
    auth = make(check=lambda h, p: seen.append(h) or False)
    assert auth.login("någon", "rätt", "10.0.0.1")[0] == "wrong"
    assert seen and seen[0] != "scrypt:x$y$z"  # lösenordet kontrolleras ändå, mot en låtsas-hash


def test_off_without_credentials():
    auth = web_auth.Auth(lambda: None, clock=FakeClock())
    assert auth.login("admin", "rätt", "10.0.0.1") == ("off", None)
    assert not auth.configured() and not auth.allowed("x", "10.0.0.1")


def test_tokens_are_new_each_login():
    auth = make()
    a = auth.login("admin", "rätt", "10.0.0.1")[1]
    b = auth.login("admin", "rätt", "10.0.0.1")[1]
    assert a and b and a != b and len(a) >= 40


def test_allowed_by_cookie_or_ip_grant():
    auth = make()
    token = auth.login("admin", "rätt", "10.0.0.1")[1]
    assert auth.allowed(token, "10.0.0.1")
    assert auth.allowed(None, "10.0.0.1")  # startfilen från samma dator
    assert not auth.allowed(token, "10.0.0.9")  # samma cookie från en annan dator
    assert not auth.allowed("påhittad", "10.0.0.9")


def test_expiry():
    clock = FakeClock()
    auth = make(clock)
    token = auth.login("admin", "rätt", "10.0.0.1")[1]
    clock.sleep(web_auth.SESSION_S - 1)
    assert auth.allowed(token, "10.0.0.1")
    clock.sleep(2)
    assert not auth.allowed(token, "10.0.0.1") and not auth.allowed(None, "10.0.0.1")
    assert auth.sessions() == 0


def test_logout_removes_ip_grant_only_when_last_session():
    auth = make()
    a = auth.login("admin", "rätt", "10.0.0.1")[1]
    b = auth.login("admin", "rätt", "10.0.0.1")[1]
    auth.logout(a)
    assert auth.allowed(None, "10.0.0.1") and auth.allowed(b, "10.0.0.1")
    auth.logout(b)
    assert not auth.allowed(None, "10.0.0.1")
    auth.logout("finns inte")
    auth.logout(None)


def test_rate_limit_per_ip_then_recovers():
    clock = FakeClock()
    auth = make(clock)
    for _ in range(web_auth.RATE_PER_IP):
        assert auth.login("admin", "fel", "10.0.0.1")[0] == "wrong"
    assert auth.login("admin", "rätt", "10.0.0.1")[0] == "rate"
    assert auth.login("admin", "rätt", "10.0.0.2")[0] == "ok"  # en annan dator påverkas inte
    clock.sleep(web_auth.RATE_WINDOW_S)
    assert auth.login("admin", "rätt", "10.0.0.1")[0] == "ok"


def test_rate_limit_total():
    auth = make()
    for i in range(web_auth.RATE_TOTAL):
        auth.login("admin", "fel", f"10.0.1.{i}")
    assert auth.login("admin", "rätt", "10.0.2.1")[0] == "rate"


def test_rate_table_is_bounded():
    clock = FakeClock()
    auth = make(clock)
    for i in range(web_auth.RATE_MAX_IPS + 50):
        clock.sleep(10)  # under totalgränsen
        auth.login("admin", "fel", f"10.{i // 250}.{i % 250}.1")
    assert len(auth._attempts) <= web_auth.RATE_MAX_IPS


@pytest.mark.parametrize("user,pw", [(None, "rätt"), ("admin", None), ("admin", "x" * 2000), ("a" * 500, "rätt")])
def test_bad_input_is_wrong_not_crash(user, pw):
    assert make().login(user, pw, "10.0.0.1")[0] == "wrong"
