import pytest

from dagag.core.lock import LockBusy, diagnose_lock


def test_lock_can_be_taken(dagag_env):
    with diagnose_lock():
        assert (dagag_env.run / "diagnose.lock").exists()


def test_second_attempt_while_held_raises_lockbusy():
    with diagnose_lock():
        with pytest.raises(LockBusy):
            with diagnose_lock():
                pytest.fail("det andra låset fick inte tas")


def test_lock_released_after_block():
    with diagnose_lock():
        pass
    with diagnose_lock():
        pass


def test_lock_released_when_block_raises():
    with pytest.raises(RuntimeError):
        with diagnose_lock():
            raise RuntimeError("boom")
    with diagnose_lock():
        pass


def test_failed_attempt_does_not_release_first_lock():
    with diagnose_lock():
        with pytest.raises(LockBusy):
            with diagnose_lock():
                pass
        with pytest.raises(LockBusy):
            with diagnose_lock():
                pass


def test_lockbusy_is_runtimeerror():
    assert issubclass(LockBusy, RuntimeError)


def test_creates_run_dir(dagag_env, monkeypatch, tmp_path):
    monkeypatch.setenv("DAGAG_RUN_DIR", str(tmp_path / "nytt" / "run"))
    with diagnose_lock():
        assert (tmp_path / "nytt" / "run" / "diagnose.lock").exists()


def test_falls_back_to_state_dir_when_run_dir_is_unusable(dagag_env, monkeypatch, tmp_path):
    from dagag import paths

    blocker = tmp_path / "blocker"
    blocker.write_text("x")  # en fil där katalogen skulle skapas
    monkeypatch.setenv("DAGAG_RUN_DIR", str(blocker / "run"))
    with diagnose_lock():
        assert (paths.state_dir() / "diagnose.lock").exists()
        with pytest.raises(LockBusy):
            with diagnose_lock():
                pass
