import threading

from dagag.pc.launcher import Params
from dagag.pc.tokens import MAX_VALID, TokenStore, looks_like_token

P = Params("windows", ("all",), "", "sv")


def make(clock):
    events = []
    return TokenStore(clock=clock, on_change=events.append), events


def test_token_is_random_urlsafe_and_unique(clock):
    s, _ = make(clock)
    a, b = s.create(P, 1800), s.create(P, 1800)
    assert a.value != b.value and looks_like_token(a.value) and len(a.value) >= 43


def test_state_transitions(clock):
    s, events = make(clock)
    t = s.create(P, 1800)
    assert s.status(t.value) == ("waiting", None)
    assert s.mark_running(t.value).state == "running"
    assert s.mark_running(t.value) is not None  # zipen får hämtas flera gånger
    assert s.status(t.value) == ("running", None)
    assert s.claim_upload(t.value) is not None
    assert s.status(t.value) == ("running", None)  # pågående uppladdning syns som running
    s.finish(t.value, 12)
    assert s.status(t.value) == ("done", 12)
    assert events == ["waiting", "running", "done"]


def test_upload_token_is_single_use(clock):
    s, _ = make(clock)
    t = s.create(P, 1800)
    assert s.claim_upload(t.value) is not None
    assert s.claim_upload(t.value) is None  # redan tagen
    s.finish(t.value, 1)
    assert s.claim_upload(t.value) is None
    assert s.get(t.value) is None and s.mark_running(t.value) is None


def test_release_makes_token_usable_again(clock):
    s, _ = make(clock)
    t = s.create(P, 1800)
    s.mark_running(t.value)
    s.claim_upload(t.value)
    s.release(t.value)
    assert s.status(t.value) == ("running", None)
    assert s.claim_upload(t.value) is not None


def test_expiry(clock):
    s, events = make(clock)
    t = s.create(P, 60)
    clock.now += 59
    assert s.get(t.value) is not None
    clock.now += 2
    assert s.get(t.value) is None
    assert s.status(t.value) == ("expired", None)
    assert s.claim_upload(t.value) is None
    assert "expired" in events


def test_unknown_and_malformed_tokens_are_expired(clock):
    s, _ = make(clock)
    for value in ("", None, "x", "a" * 43, "../etc/passwd" + "a" * 30, 5):
        assert s.status(value) == ("expired", None)
        assert s.get(value) is None and s.claim_upload(value) is None


def test_done_token_status_lives_until_ttl(clock):
    s, _ = make(clock)
    t = s.create(P, 100)
    s.claim_upload(t.value)
    s.finish(t.value, 3)
    clock.now += 99
    assert s.status(t.value) == ("done", 3)
    clock.now += 2
    assert s.status(t.value) == ("expired", None)


def test_max_20_valid_tokens_oldest_dropped(clock):
    s, _ = make(clock)
    made = []
    for _ in range(MAX_VALID + 3):
        clock.now += 1
        made.append(s.create(P, 1800))
    assert [s.get(t.value) is not None for t in made] == [False] * 3 + [True] * MAX_VALID


def test_done_tokens_do_not_count_as_valid(clock):
    s, _ = make(clock)
    first = s.create(P, 1800)
    s.claim_upload(first.value)
    s.finish(first.value, 1)
    others = [s.create(P, 1800) for _ in range(MAX_VALID)]
    assert s.status(first.value) == ("done", 1)
    assert all(s.get(t.value) for t in others)


def test_only_one_of_many_concurrent_uploads_wins(clock):
    s, _ = make(clock)
    t = s.create(P, 1800)
    wins = []
    barrier = threading.Barrier(16)

    def attempt():
        barrier.wait()
        if s.claim_upload(t.value) is not None:
            wins.append(1)

    threads = [threading.Thread(target=attempt) for _ in range(16)]
    [th.start() for th in threads]
    [th.join() for th in threads]
    assert len(wins) == 1


def test_concurrent_create_is_safe(clock):
    s, _ = make(clock)
    out = []

    def work():
        for _ in range(10):
            out.append(s.create(P, 1800).value)

    threads = [threading.Thread(target=work) for _ in range(8)]
    [th.start() for th in threads]
    [th.join() for th in threads]
    assert len(set(out)) == 80
    assert sum(1 for v in out if s.get(v)) == MAX_VALID
