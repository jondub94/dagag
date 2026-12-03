import pytest

from dagag import config
from dagag.config import ConfigError

GOOD_SECRET = "a" * 64
GOOD_HASH = "scrypt:32768:8:1$salt$" + "ab" * 32

# minst ett ogiltigt värde per inställning
INVALID = {
    "interface": ["-eth0", "eth 0", "a" * 16, "eth0;ls", ""],
    "dns_test_name": ["bad name", "-x.com", "a" * 254, "127.1", "0x7f000001", ""],
    "external_ping_ip": ["999.999.999.999", "::1", "example.com", "127.1", ""],
    "external_tcp_target": ["1.1.1.1", "1.1.1.1:0", "1.1.1.1:70000", "1.1.1.1:abc", "bad host:443", ""],
    "extra_dns_servers": ["", "1.1.1.1,999.1.1.1", "1.1.1.1,2.2.2.2,3.3.3.3,4.4.4.4,5.5.5.5,6.6.6.6", "::1"],
    "dhcp_wait_s": ["abc", "4", "301", "-5", "1.5", ""],
    "lldp_wait_s": ["abc", "301", "-1"],
    "gateway_ping_count": ["0", "51", "x"],
    "latency_warn_ms": ["0", "10001", "x"],
    "loss_warn_pct": ["101", "-1", "x"],
    "loss_fail_pct": ["0", "101", "x"],
    "retention_runs": ["9", "5001", "x"],
    "web_enabled": ["2", "yes", "", "-1"],
    "pc_mode_enabled": ["2", "true"],
    "pc_token_ttl_s": ["59", "86401", "x"],
    "pc_max_upload_kb": ["63", "16385", "x"],
    "last_exported_id": ["-1", "x", "1000000001"],
}


def test_every_setting_has_invalid_cases():
    assert set(INVALID) == set(config.SETTINGS)


@pytest.mark.parametrize("key", list(config.SETTINGS))
def test_default_validates(key):
    s = config.SETTINGS[key]
    assert config.validate(key, s.default) == s.default


def test_defaults_dict_matches_settings():
    assert config.defaults() == {k: s.default for k, s in config.SETTINGS.items()}


@pytest.mark.parametrize("key,value", [(k, v) for k, vs in INVALID.items() for v in vs])
def test_invalid_values_raise(key, value):
    with pytest.raises(ConfigError):
        config.validate(key, value)


def test_unknown_key():
    with pytest.raises(ConfigError):
        config.validate("finns_inte", "1")


def test_config_error_is_valueerror():
    assert issubclass(ConfigError, ValueError)


@pytest.mark.parametrize("key,value,expected", [
    ("interface", " eno1 ", "eno1"),
    ("dhcp_wait_s", "030", "30"),
    ("external_ping_ip", " 9.9.9.9 ", "9.9.9.9"),
    ("external_tcp_target", "example.com:8443", "example.com:8443"),
    ("external_tcp_target", "9.9.9.9:053", "9.9.9.9:53"),
    ("extra_dns_servers", "9.9.9.9, 1.1.1.1", "9.9.9.9,1.1.1.1"),
    ("web_enabled", "1", "1"),
])
def test_normalisation(key, value, expected):
    assert config.validate(key, value) == expected


def test_only_last_exported_id_is_not_user_settable():
    assert [k for k, s in config.SETTINGS.items() if not s.user_settable] == ["last_exported_id"]


def test_extra_dns_servers_max_five():
    assert config.validate("extra_dns_servers", "1.1.1.1,2.2.2.2,3.3.3.3,4.4.4.4,5.5.5.5")
    with pytest.raises(ConfigError):
        config.validate("extra_dns_servers", "1.1.1.1,2.2.2.2,3.3.3.3,4.4.4.4,5.5.5.5,6.6.6.6")


# --- admin_config -----------------------------------------------------------------


def good_env(**over):
    env = {"DAGAG_SECRET_KEY": GOOD_SECRET, "DAGAG_ADMIN_PASSWORD_HASH": GOOD_HASH}
    env.update(over)
    return env


def test_admin_config_ok_with_defaults():
    cfg = config.admin_config(good_env())
    assert cfg.user == "admin"
    assert cfg.bind_host == "0.0.0.0"
    assert cfg.bind_port == 8080
    assert cfg.secret_key == GOOD_SECRET
    assert cfg.password_hash == GOOD_HASH


def test_admin_config_custom_values():
    cfg = config.admin_config(good_env(DAGAG_ADMIN_USER=" root ", DAGAG_BIND_HOST="127.0.0.1", DAGAG_BIND_PORT="9000"))
    assert (cfg.user, cfg.bind_host, cfg.bind_port) == ("root", "127.0.0.1", 9000)


@pytest.mark.parametrize("secret", ["", "kort", "a" * 31])
def test_admin_config_rejects_short_secret(secret):
    with pytest.raises(ConfigError):
        config.admin_config(good_env(DAGAG_SECRET_KEY=secret))


def test_admin_config_rejects_missing_secret():
    env = good_env()
    del env["DAGAG_SECRET_KEY"]
    with pytest.raises(ConfigError):
        config.admin_config(env)


def test_admin_config_rejects_example_secret(monkeypatch):
    # exempelvärdet ska avvisas även om det skulle vara långt nog
    monkeypatch.setattr(config, "_ENV_EXAMPLE_SECRET", "x" * 40)
    with pytest.raises(ConfigError):
        config.admin_config(good_env(DAGAG_SECRET_KEY="x" * 40))


def test_admin_config_rejects_real_example_secret():
    with pytest.raises(ConfigError):
        config.admin_config(good_env(DAGAG_SECRET_KEY=config._ENV_EXAMPLE_SECRET))


@pytest.mark.parametrize("pw", ["", "pbkdf2:sha256:1$x$y", "plaintext", "xscrypt:1$a$b", "scrypt:BYT-UT-MOT-HASH"])
def test_admin_config_rejects_bad_hash(pw):
    with pytest.raises(ConfigError):
        config.admin_config(good_env(DAGAG_ADMIN_PASSWORD_HASH=pw))


def test_admin_config_rejects_missing_hash():
    env = good_env()
    del env["DAGAG_ADMIN_PASSWORD_HASH"]
    with pytest.raises(ConfigError):
        config.admin_config(env)


@pytest.mark.parametrize("over", [{"DAGAG_BIND_HOST": "localhost"}, {"DAGAG_BIND_HOST": "::1"},
                                  {"DAGAG_BIND_PORT": "0"}, {"DAGAG_BIND_PORT": "99999"},
                                  {"DAGAG_BIND_PORT": "abc"}])
def test_admin_config_rejects_bad_bind(over):
    with pytest.raises(ConfigError):
        config.admin_config(good_env(**over))


def test_admin_config_reads_os_environ_by_default(monkeypatch):
    monkeypatch.delenv("DAGAG_SECRET_KEY", raising=False)
    with pytest.raises(ConfigError):
        config.admin_config()
    monkeypatch.setenv("DAGAG_SECRET_KEY", GOOD_SECRET)
    monkeypatch.setenv("DAGAG_ADMIN_PASSWORD_HASH", GOOD_HASH)
    assert config.admin_config().secret_key == GOOD_SECRET
