"""F.I.X.A.R. i datorläget: startval, token-livscykel, propose/answer/decide/log och resultatvyerna.

Reglerna som testas (dagag/pc/fixar.py): inget körs utan ett ja som personen gett i webbläsaren, bara risk low,
och Pin skapar aldrig förslag eller kommandon själv.
"""

import json
import re
import shutil

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag import paths
from dagag.core import db
from dagag.pc import fixar, launcher
from dagag.pc.launcher import Params, parse_request
from dagag.pc.tokens import FIXING, TokenStore

H = {"X-Dagag": "1"}
OTHER_IP = "169.254.7.7"
TOKEN = "TESTTOKEN_abcdefghijklmnopqrstuvwxyz0123456789ABC"
CMD = 'Restart-Service -Name Spooler -Force'


def nonce(n=1):
    return f"{n:032x}"


def proposal(n=1, **over):
    body = {"nonce": nonce(n), "fix_id": "FIX_RESTART_SPOOLER", "title": "Starta om utskriftskön",
            "explain": "Startar om tjänsten som hanterar utskrifter.", "warn": "", "risk": "low", "admin": True,
            "command": CMD}
    body.update(over)
    return body


def start_fixar(pc, **over):
    body = {"os": "windows", "symptoms": ["printer"], "start": "today", "lang": "sv", "fixar": True}
    body.update(over)
    return pc.post("/pc/start", json=body, headers=H)


def to_fixing(pc, pc_demo, **over):
    """Start + uppladdning med F.I.X.A.R. valt. Returnerar (token, run_id)."""
    token = start_fixar(pc, **over).get_json()["token"]
    pc.get(f"/pc/bundle/{token}.zip")
    resp = pc.post("/pc/upload", json={"results": pc_demo, "summary": "sammanfattning"}, headers={"X-Dagag-Token": token})
    assert resp.status_code == 200
    return token, resp.get_json()["run_id"]


def th(token):
    return {"X-Dagag-Token": token}


def propose(pc, token, n=1, **over):
    return pc.post("/pc/fixar/propose", json=proposal(n, **over), headers=th(token))


def answer(pc, token, n=1):
    return pc.get(f"/pc/fixar/answer?nonce={nonce(n)}", headers=th(token))


def decide(pc, token, n=1, ans="yes", headers=None):
    h = dict(H)
    h.update(headers if headers is not None else th(token))
    return pc.post("/pc/fixar/decide", json={"nonce": nonce(n), "answer": ans}, headers=h)


def log(pc, token, body):
    return pc.post("/pc/fixar/log", json=body, headers=th(token))


def final_log(items, **over):
    lg = {"tool": "F.I.X.A.R.", "version": "1.0.0", "computer": "DEMO-PC01", "started": "2026-12-03T10:00:00+01:00",
          "finished": "2026-12-03T10:01:00+01:00", "mode": "pin", "language": "sv", "admin": True,
          "report_path": r"C:\Users\x\results.json", "report_version": "1.8.0", "anonymized": False,
          "library": {"version": "2026.12.03-1", "sha256": "ab" * 32}, "invalid_entries": [], "items": items,
          "exit_code": 0}
    lg.update(over)
    return {"type": "final", "log": lg}


def item(n=1, result="fixed", **over):
    it = {"fix_id": "FIX_RESTART_SPOOLER", "matches": ["SVC_STOPPED_SPOOLER"], "answer": "yes", "result": result,
          "error": None, "started": "2026-12-03T10:00:10+01:00", "seconds": 4.2, "verified": result == "fixed",
          "nonce": nonce(n), "undo": None}
    it.update(over)
    return it


def stored_runs():
    conn = db.connect()
    db.init(conn)
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM runs ORDER BY id")]
    finally:
        conn.close()


# --- startvalet och startprogrammet -------------------------------------------------------------------------

def test_parse_request_fixar_option():
    base = {"os": "windows", "symptoms": ["all"]}
    assert parse_request(base).fixar is False
    assert parse_request({**base, "fixar": True}).fixar is True
    assert parse_request({**base, "fixar": False}).fixar is False


@pytest.mark.parametrize("bad", ["true", 1, 0, None, [], "yes"])
def test_parse_request_fixar_must_be_bool(bad):
    with pytest.raises(ValueError):
        parse_request({"os": "windows", "symptoms": ["all"], "fixar": bad})


@pytest.mark.parametrize("os_name", ["mac", "linux"])
def test_fixar_is_windows_only(os_name):
    with pytest.raises(ValueError):
        parse_request({"os": os_name, "symptoms": ["all"], "fixar": True})
    with pytest.raises(ValueError):
        launcher.unix_sh(TOKEN, PC_BOX_IP, 8080, Params(os_name, ("all",), "", "sv", True))


def test_launcher_rejects_unchecked_fixar_value():
    with pytest.raises(ValueError):
        launcher.windows_cmd(TOKEN, PC_BOX_IP, 8080, Params("windows", ("all",), "", "sv", "$(calc)"))  # type: ignore[arg-type]


def win(**over):
    p = parse_request({"os": "windows", "symptoms": ["printer"], "start": "", "lang": "sv", **over})
    return launcher.windows_cmd(TOKEN, PC_BOX_IP, 8080, p)


def test_cmd_without_fixar_has_no_fixar_code():
    text = win()
    assert "FIXAR" not in text and "RunAs" not in text and "F.I.X.A.R." not in text


def test_cmd_with_fixar_starts_it_elevated_after_the_upload():
    text = win(fixar=True)
    assert text.index("/upload") < text.index("FIXAR.ps1") < text.index("Klart - titta")
    assert "-Verb RunAs -Wait" in text
    assert "'-PinUrl', 'http://169.254.100.27:8080'" in text and "'-Token', $token" in text
    assert "'-Report', $found.FullName" in text and "'-Lang', 'sv'" in text
    # UAC avvisad: kör utan admin i samma fönster
    assert "catch {" in text and "& powershell.exe @fixList" in text
    assert not re.search(r"@@[A-Z_]+@@", text) and "\n" not in text.replace("\r\n", "")


def test_cmd_with_fixar_english_and_no_other_text_from_request():
    text = win(fixar=True, lang="en")
    assert "'-Lang', 'en'" in text and "Windows now asks whether F.I.X.A.R. may start as administrator" in text
    # Samma mall oavsett val: allt utom de kontrollerade platshållarna är konstant.
    assert win(fixar=True, symptoms=["audio"]).replace("audio", "printer") == win(fixar=True)


def test_cmd_fixar_checks_that_the_files_exist():
    text = win(fixar=True)
    assert "Test-Path -LiteralPath $fixar" in text and "Test-Path -LiteralPath $fixlib" in text


def test_start_endpoint_fixar(pc):
    data = start_fixar(pc).get_json()
    assert data["fixar"] is True
    cmd = pc.get(data["download_url"]).get_data(as_text=True)
    assert "FIXAR.ps1" in cmd
    assert start_fixar(pc, fixar=False).get_json()["fixar"] is False
    resp = pc.post("/pc/start", json={"os": "windows", "symptoms": ["all"]}, headers=H)
    assert resp.get_json()["fixar"] is False


@pytest.mark.parametrize("over", [{"fixar": "ja"}, {"fixar": 1}, {"os": "mac"}, {"os": "linux"}])
def test_start_endpoint_rejects_bad_fixar(pc, over):
    assert start_fixar(pc, **over).status_code == 400


def test_start_without_fixar_files_on_box_just_offers_no_fixes(pc, pc_dubar):
    shutil.rmtree(pc_dubar / "fixar")
    assert pc.get("/pc/info").get_json()["fixar"] is False
    data = start_fixar(pc).get_json()
    assert data["fixar"] is False
    assert "FIXAR" not in pc.get(data["download_url"]).get_data(as_text=True)
    zip_resp = pc.get(f"/pc/bundle/{data['token']}.zip")
    assert zip_resp.status_code == 200  # D.U.B.A.R. fungerar som vanligt


# --- token-livscykel --------------------------------------------------------------------------------------

FP = Params("windows", ("all",), "", "sv", True)


def make(clock):
    events = []
    return TokenStore(clock=clock, on_change=events.append), events


def test_fixar_token_goes_to_fixing_after_upload(clock):
    s, events = make(clock)
    t = s.create(FP, 1800)
    s.mark_running(t.value)
    assert s.claim_upload(t.value) is not None
    s.finish(t.value, 7, PC_CLIENT_IP)
    assert s.status(t.value) == ("fixing", 7)
    assert events == ["waiting", "running", "fixing"]
    assert s.claim_upload(t.value) is None and s.get(t.value) is None  # varken ny uppladdning eller ny nedladdning


def test_fixing_token_outlives_the_normal_ttl_but_not_the_fixar_ttl(clock):
    s, _ = make(clock)
    t = s.create(FP, 1800)
    s.claim_upload(t.value)
    clock.now += 1700
    s.finish(t.value, 1, PC_CLIENT_IP)
    clock.now += fixar.FIXAR_TTL_S - 1
    assert s.status(t.value) == ("fixing", 1)
    clock.now += 2
    assert s.status(t.value) == ("expired", None)


def test_fixar_final_makes_token_done_and_blocks_more_proposals(clock):
    s, events = make(clock)
    t = s.create(FP, 1800)
    s.claim_upload(t.value)
    s.finish(t.value, 1, PC_CLIENT_IP)
    log = fixar.parse_final(final_log([]))
    run_id, stored = s.fixar_finish(t.value, PC_CLIENT_IP, log)
    assert run_id == 1 and stored["state"] == "done" and events[-1] == "done"
    assert s.status(t.value) == ("done", 1)
    with pytest.raises(fixar.FixarError) as e:
        s.fixar_op(t.value, PC_CLIENT_IP, lambda ses, now: ses.propose(fixar.parse_proposal(proposal()), now))
    assert e.value.status == 403
    # läsa går fortfarande
    assert s.fixar_op(t.value, PC_CLIENT_IP, lambda ses, now: ses.view(now), read_only=True)["final"] is not None


def test_token_without_fixar_goes_straight_to_done(clock):
    s, events = make(clock)
    t = s.create(Params("windows", ("all",), "", "sv"), 1800)
    s.claim_upload(t.value)
    s.finish(t.value, 3, PC_CLIENT_IP)
    assert s.status(t.value) == ("done", 3) and events[-1] == "done"
    with pytest.raises(fixar.FixarError):
        s.fixar_op(t.value, PC_CLIENT_IP, lambda ses, now: None)


@pytest.mark.parametrize("state_step", ["waiting", "running", "uploading"])
def test_fixar_ops_refused_before_upload_is_finished(clock, state_step):
    s, _ = make(clock)
    t = s.create(FP, 1800)
    if state_step in ("running", "uploading"):
        s.mark_running(t.value)
    if state_step == "uploading":
        s.claim_upload(t.value)
    with pytest.raises(fixar.FixarError) as e:
        s.fixar_op(t.value, PC_CLIENT_IP, lambda ses, now: None)
    assert e.value.status == 403


def test_fixar_ops_refused_for_other_client_ip_and_unknown_token(clock):
    s, _ = make(clock)
    t = s.create(FP, 1800)
    s.claim_upload(t.value)
    s.finish(t.value, 1, PC_CLIENT_IP)
    for tok, ip in ((t.value, OTHER_IP), (t.value, ""), ("x" * 43, PC_CLIENT_IP), ("", PC_CLIENT_IP), (None, PC_CLIENT_IP)):
        with pytest.raises(fixar.FixarError) as e:
            s.fixar_op(tok, ip, lambda ses, now: None, read_only=True)
        assert e.value.status == 403
    assert s.status(t.value)[0] == FIXING


def test_failed_upload_does_not_start_fixing(clock):
    s, _ = make(clock)
    t = s.create(FP, 1800)
    s.claim_upload(t.value)
    s.release(t.value)
    assert s.status(t.value) == ("waiting", None)


# --- /pc/status och uppladdning ------------------------------------------------------------------------------

def test_status_shows_fixing_and_run_page_is_readable(pc, pc_app, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    assert pc.get(f"/pc/status?token={token}").get_json() == {"state": "fixing", "run_id": run_id}
    assert pc_app.hooks == ["waiting", "running", "fixing"]
    view = pc.get(f"/pc/runs/{run_id}.json").get_json()
    assert view["fixar"] == {"offered": True, "state": "fixing", "items": [], "final": None}


def test_run_without_fixar_has_null_fixar(pc, pc_demo):
    token = pc.post("/pc/start", json={"os": "windows", "symptoms": ["all"]}, headers=H).get_json()["token"]
    run_id = pc.post("/pc/upload", json={"results": pc_demo, "summary": ""}, headers=th(token)).get_json()["run_id"]
    assert pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"] is None
    assert "F.I.X.A.R." not in pc.get(f"/pc/runs/{run_id}/sammanfattning.txt").get_data(as_text=True)
    assert pc.get(f"/pc/fixar/status?token={token}").status_code == 404


# --- propose ----------------------------------------------------------------------------------------------

def test_pin_never_creates_proposals_or_answers_yes_on_its_own(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    status = pc.get(f"/pc/fixar/status?token={token}").get_json()
    assert status["state"] == "fixing" and status["proposals"] == [] and status["final"] is None
    assert answer(pc, token).status_code == 404  # ingen nonce, inget svar
    assert decide(pc, token).status_code == 404  # inget att svara på


def test_propose_then_answer_is_pending_until_decide(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    assert propose(pc, token).get_json() == {"ok": True, "nonce": nonce()}
    for _ in range(3):
        assert answer(pc, token).get_json() == {"answer": "pending", "nonce": nonce()}
    status = pc.get(f"/pc/fixar/status?token={token}").get_json()
    (p,) = status["proposals"]
    assert p["command"] == CMD and p["answer"] == "pending" and p["title"] == "Starta om utskriftskön"
    assert decide(pc, token).get_json() == {"nonce": nonce(), "answer": "yes"}
    assert answer(pc, token).get_json() == {"answer": "yes", "nonce": nonce()}


def test_answer_accepts_token_in_header_only_and_ignores_query_token(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    # F.I.X.A.R. lägger även token i frågesträngen; Pin läser den bara ur headern
    assert pc.get(f"/pc/fixar/answer?token={token}&nonce={nonce()}", headers=th(token)).status_code == 200
    assert pc.get(f"/pc/fixar/answer?token={token}&nonce={nonce()}").status_code == 403


@pytest.mark.parametrize("bad", ["", "g" * 32, "A" * 32, "a" * 31, "a" * 33, nonce() + "\n", " " + nonce(), 5, None, ["a" * 32]])
def test_propose_rejects_bad_nonce(pc, pc_demo, bad):
    token, _ = to_fixing(pc, pc_demo)
    assert propose(pc, token, nonce=bad).status_code == 400
    assert pc.get(f"/pc/fixar/status?token={token}").get_json()["proposals"] == []


@pytest.mark.parametrize("over", [
    {"fix_id": "FIX"}, {"fix_id": "fix_restart"}, {"fix_id": "FIX_" + "A" * 61}, {"fix_id": "FIX_A B"}, {"fix_id": 5},
    {"fix_id": "FIX_A\n"}, {"risk": "none"}, {"risk": "LOW"}, {"risk": None}, {"admin": "true"}, {"admin": 1},
    {"title": ""}, {"title": "  "}, {"title": 5}, {"explain": ""}, {"warn": None}, {"command": ""}, {"command": 5},
    {"command": "Get-Date\nRemove-Item C:\\"}, {"command": "Get-Date\x1b[31m"}, {"command": "x" * 501},
    {"title": "x" * 121}, {"explain": "x" * 601}, {"warn": "x" * 301},
])
def test_propose_rejects_bad_fields(pc, pc_demo, over):
    token, _ = to_fixing(pc, pc_demo)
    assert propose(pc, token, **over).status_code == 400


def test_propose_field_limits_are_inclusive_and_texts_are_sanitized(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    resp = propose(pc, token, title="x" * 120, explain="y" * 600, warn="z" * 300, command="c" * 500)
    assert resp.status_code == 200
    resp = propose(pc, token, 2, title="Rad\x1b[31m ett\x07", explain="a\u0085b", warn="")
    assert resp.status_code == 200
    p = pc.get(f"/pc/fixar/status?token={token}").get_json()["proposals"][1]
    assert p["title"] == "Rad[31m ett" and p["explain"] == "ab"  # styrtecken borta


@pytest.mark.parametrize("body", [[], "x", 5, None, {}, {"nonce": nonce()}])
def test_propose_rejects_non_objects_and_missing_fields(pc, pc_demo, body):
    token, _ = to_fixing(pc, pc_demo)
    assert pc.post("/pc/fixar/propose", json=body, headers=th(token)).status_code == 400


def test_propose_rejects_wrong_content_type_and_oversize(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    assert pc.post("/pc/fixar/propose", data=json.dumps(proposal()), headers=th(token)).status_code == 400
    big = json.dumps(proposal(explain="x" * 20000))
    assert pc.post("/pc/fixar/propose", data=big, content_type="application/json", headers=th(token)).status_code == 413
    assert pc.post("/pc/fixar/propose", data=b"{nope", content_type="application/json", headers=th(token)).status_code == 400


def test_propose_with_wrong_or_missing_token(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    for h in ({}, th("x" * 43), th(""), th(token[:-1] + "_")):
        assert pc.post("/pc/fixar/propose", json=proposal(), headers=h).status_code == 403
    assert pc.get(f"/pc/fixar/status?token={token}").get_json()["proposals"] == []


def test_propose_before_upload_is_refused(pc):
    token = start_fixar(pc).get_json()["token"]
    assert propose(pc, token).status_code == 403
    pc.get(f"/pc/bundle/{token}.zip")
    assert propose(pc, token).status_code == 403


def test_propose_from_other_client_ip_is_refused(pc, pc_app, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    other = pc_app.test_client()
    other.environ_base["REMOTE_ADDR"] = OTHER_IP
    assert propose(other, token).status_code == 403
    assert propose(pc, token).status_code == 200


def test_duplicate_nonce_is_refused(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    assert propose(pc, token).status_code == 200
    assert propose(pc, token).status_code == 409


def test_too_many_proposals(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    for n in range(1, fixar.MAX_PROPOSALS + 1):
        assert propose(pc, token, n).status_code == 200
    resp = propose(pc, token, fixar.MAX_PROPOSALS + 1)
    assert resp.status_code == 429
    assert len(pc.get(f"/pc/fixar/status?token={token}").get_json()["proposals"]) == fixar.MAX_PROPOSALS


def test_proposals_are_per_token(pc, pc_demo):
    t1, _ = to_fixing(pc, pc_demo)
    t2, _ = to_fixing(pc, pc_demo)
    propose(pc, t1)
    assert answer(pc, t2).status_code == 404
    assert propose(pc, t2).status_code == 200  # samma nonce på en annan token är en annan sak


# --- decide ---------------------------------------------------------------------------------------------

def test_decide_only_flips_pending_once(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    assert decide(pc, token, ans="no").status_code == 200
    assert decide(pc, token, ans="yes").status_code == 409  # ett nej kan inte bli ja
    assert answer(pc, token).get_json()["answer"] == "no"
    propose(pc, token, 2)
    assert decide(pc, token, 2, "yes").status_code == 200
    assert decide(pc, token, 2, "no").status_code == 409  # och ett ja kan inte tas tillbaka i efterhand
    assert answer(pc, token, 2).get_json()["answer"] == "yes"


def test_decide_requires_x_dagag_header_and_valid_token(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    body = {"nonce": nonce(), "answer": "yes"}
    assert pc.post("/pc/fixar/decide", json=body, headers=th(token)).status_code == 403  # utan X-Dagag: 1
    assert pc.post("/pc/fixar/decide", json=body, headers=H).status_code == 403  # utan token
    assert decide(pc, token, headers=th("y" * 43)).status_code == 403
    assert answer(pc, token).get_json()["answer"] == "pending"


def test_decide_from_other_client_ip_is_refused(pc, pc_app, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    other = pc_app.test_client()
    other.environ_base["REMOTE_ADDR"] = OTHER_IP
    assert decide(other, token).status_code == 403
    assert pc.get(f"/pc/fixar/status?token={token}").get_json()["proposals"][0]["answer"] == "pending"
    assert other.get(f"/pc/fixar/status?token={token}").status_code == 404
    assert other.get(f"/pc/fixar/answer?nonce={nonce()}", headers=th(token)).status_code == 403


@pytest.mark.parametrize("body", [
    {"nonce": "x", "answer": "yes"}, {"nonce": "a" * 32, "answer": "maybe"}, {"nonce": "a" * 32, "answer": "YES"},
    {"nonce": "a" * 32, "answer": True}, {"nonce": "a" * 32}, {"answer": "yes"}, {"nonce": "a" * 32, "answer": "pending"},
    {"nonce": "a" * 32, "answer": ["yes"]}, [], "yes",
])
def test_decide_rejects_bad_bodies(pc, pc_demo, body):
    token, _ = to_fixing(pc, pc_demo)
    resp = pc.post("/pc/fixar/decide", json=body, headers={**H, **th(token)})
    assert resp.status_code == 400


def test_decide_unknown_nonce_is_404(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    assert decide(pc, token, 99).status_code == 404


def test_decide_oversized_body(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    big = json.dumps({"nonce": nonce(), "answer": "yes", "x": "y" * 2000})
    assert pc.post("/pc/fixar/decide", data=big, content_type="application/json", headers={**H, **th(token)}).status_code == 413


def test_risk_other_than_low_can_never_be_yes(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    for n, risk in ((1, "medium"), (2, "high")):
        assert propose(pc, token, n, risk=risk).status_code == 200  # visas som rekommendation
        assert decide(pc, token, n, "yes").status_code == 409
        assert answer(pc, token, n).get_json()["answer"] == "pending"
        assert decide(pc, token, n, "no").status_code == 200


def test_proposal_times_out_as_no_and_a_late_click_cannot_make_it_yes(pc, pc_demo, clock):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    clock.now += fixar.ANSWER_TIMEOUT_S - 1
    assert answer(pc, token).get_json()["answer"] == "pending"
    clock.now += 2
    assert answer(pc, token).get_json()["answer"] == "no"
    assert decide(pc, token, ans="yes").status_code == 409
    assert answer(pc, token).get_json()["answer"] == "no"
    (p,) = pc.get(f"/pc/fixar/status?token={token}").get_json()["proposals"]
    assert p["answer"] == "no" and p["timed_out"] is True


def test_decide_after_f_i_x_a_r_moved_on_cannot_turn_into_yes(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    assert log(pc, token, {"type": "result", "nonce": nonce(), "fix_id": "FIX_RESTART_SPOOLER", "result": "declined",
                           "error": "timeout"}).status_code == 200
    assert decide(pc, token, ans="yes").status_code == 409
    assert answer(pc, token).get_json()["answer"] == "no"


# --- log: result och final ----------------------------------------------------------------------------------

def result_body(n=1, result="fixed", **over):
    b = {"type": "result", "nonce": nonce(n), "fix_id": "FIX_RESTART_SPOOLER", "result": result, "error": None}
    b.update(over)
    return b


def test_result_requires_a_yes_for_ran_results(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    for res in ("fixed", "still_there", "failed"):
        assert log(pc, token, result_body(result=res)).status_code == 409  # Pin har aldrig sagt ja
    decide(pc, token, ans="yes")
    assert log(pc, token, result_body(result="fixed")).status_code == 200
    assert log(pc, token, result_body(result="failed")).status_code == 409  # bara ett resultat per förslag


@pytest.mark.parametrize("over", [{"nonce": "zz"}, {"nonce": nonce(9)}, {"fix_id": "FIX_OTHER"}, {"fix_id": "nej"},
                                  {"result": "exploded"}, {"result": None}, {"type": "other"}, {"type": None}])
def test_result_validation(pc, pc_demo, over):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    decide(pc, token, ans="yes")
    assert log(pc, token, result_body(**over)).status_code in (400, 404)


def test_result_error_text_is_sanitized_and_clipped(pc, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    propose(pc, token)
    decide(pc, token, ans="yes")
    log(pc, token, result_body(result="failed", error="fel\x1b[2J" + "x" * 1000))
    (p,) = pc.get(f"/pc/fixar/status?token={token}").get_json()["proposals"]
    assert "\x1b" not in p["error"] and len(p["error"]) == 300


def test_results_are_stored_in_the_run_as_they_come(pc, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    propose(pc, token)
    decide(pc, token, ans="yes")
    log(pc, token, result_body(result="fixed"))
    fx = pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"]
    assert fx["state"] == "fixing" and fx["final"] is None
    (it,) = fx["items"]
    assert (it["fix_id"], it["answer"], it["result"], it["title"]) == ("FIX_RESTART_SPOOLER", "yes", "fixed", "Starta om utskriftskön")
    assert "command" not in it and "explain" not in it
    (row,) = stored_runs()
    assert json.loads(row["result_json"])["fixar"]["items"][0]["result"] == "fixed"
    txt = pc.get(f"/pc/runs/{run_id}/sammanfattning.txt").get_data(as_text=True)
    assert "F.I.X.A.R." in txt and "Ingen slutlogg mottogs" in txt and "(FIX_RESTART_SPOOLER): fixat" in txt


def test_final_log_closes_the_session_and_is_stored(pc, pc_app, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    propose(pc, token)
    decide(pc, token, ans="yes")
    log(pc, token, result_body(result="fixed"))
    assert log(pc, token, final_log([item(1)])).status_code == 200
    assert pc.get(f"/pc/status?token={token}").get_json() == {"state": "done", "run_id": run_id}
    assert pc_app.hooks[-1] == "done"
    fx = pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"]
    assert fx["state"] == "done" and fx["final"]["items"][0]["result"] == "fixed"
    assert fx["final"]["library"] == {"version": "2026.12.03-1", "sha256": "ab" * 32}
    assert "report_path" not in fx["final"]  # personuppgifter som inte behövs sparas inte
    # inget mer får tas emot
    assert propose(pc, token, 2).status_code == 403
    assert log(pc, token, final_log([])).status_code == 403
    assert decide(pc, token, ans="yes").status_code == 403
    # men sidan kan fortfarande läsa slutläget
    st = pc.get(f"/pc/fixar/status?token={token}").get_json()
    assert st["state"] == "done" and st["final"] is not None


def test_final_log_fills_in_undo_results_and_closes_open_proposals(pc, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    propose(pc, token, 1)
    propose(pc, token, 2, title="Ångra: Starta om utskriftskön")  # ångra-förslag, egen nonce
    propose(pc, token, 3)  # ingen svarade
    decide(pc, token, 1, "yes")
    log(pc, token, result_body(1, "still_there", error="finns kvar"))
    decide(pc, token, 2, "yes")
    undo = {"answer": "yes", "result": "done", "error": None, "nonce": nonce(2)}
    assert log(pc, token, final_log([item(1, "still_there", undo=undo, error="finns kvar")], exit_code=1)).status_code == 200
    fx = pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"]
    by = {i["nonce"]: i for i in fx["items"]}
    assert by[nonce(2)]["result"] == "done" and by[nonce(1)]["result"] == "still_there"
    assert by[nonce(3)]["answer"] == "no"  # aldrig ja för något som lämnades obesvarat


@pytest.mark.parametrize("mutate", [
    lambda b: b["log"].update(tool="DUBAR"), lambda b: b.update(log=[]), lambda b: b.update(log=None),
    lambda b: b["log"].update(items="x"), lambda b: b["log"].update(items=[1]),
    lambda b: b["log"].update(items=[item(1, "exploded")]), lambda b: b["log"].update(items=[item(1, fix_id="nope")]),
    lambda b: b["log"].update(items=[item(1, nonce="zz")]), lambda b: b["log"].update(items=[item(1, answer="maybe")]),
    lambda b: b["log"].update(items=[item(1, undo="x")]),
    lambda b: b["log"].update(items=[item(1, undo={"result": "weird", "nonce": None})]),
    lambda b: b["log"].update(items=[item(i) for i in range(1, fixar.MAX_ITEMS + 2)]),
])
def test_final_log_validation(pc, pc_demo, mutate):
    token, run_id = to_fixing(pc, pc_demo)
    body = final_log([item(1)])
    mutate(body)
    assert log(pc, token, body).status_code == 400
    assert pc.get(f"/pc/status?token={token}").get_json()["state"] == "fixing"  # inte stängd av ett dåligt försök


def test_final_log_oversize_is_413(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    assert pc.post("/pc/fixar/log", data=json.dumps(final_log([], computer="x" * 70000)), content_type="application/json",
                   headers=th(token)).status_code == 413


def test_final_log_is_sanitized_and_unknown_keys_dropped(pc, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    body = final_log([item(1, error="fel\x1b[31m" + "x" * 500, extra="hemligt")], computer="PC\x1b[0m" + "A" * 100,
                     secret="x", invalid_entries=[{"id": "FIX_X\x07", "reason": "dålig"}, "FIX_Y"])
    assert log(pc, token, body).status_code == 200
    final = pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"]["final"]
    assert "secret" not in final and "extra" not in final["items"][0]
    assert "\x1b" not in json.dumps(final) and len(final["computer"]) == 63 and len(final["items"][0]["error"]) == 300
    assert final["invalid_entries"] == [{"id": "FIX_X", "reason": "dålig"}, {"id": "FIX_Y", "reason": ""}]


def test_final_log_tolerates_what_powershell_sends_for_empty_things(pc, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    body = final_log([item(1, "skipped", nonce=None, answer=None, matches="SVC_STOPPED_SPOOLER", undo=None)],
                     invalid_entries=None, exit_code=0)
    assert log(pc, token, body).status_code == 200
    assert pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"]["final"]["items"][0]["matches"] == ["SVC_STOPPED_SPOOLER"]


def test_final_from_other_client_ip_is_refused(pc, pc_app, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    other = pc_app.test_client()
    other.environ_base["REMOTE_ADDR"] = OTHER_IP
    assert log(other, token, final_log([])).status_code == 403
    assert pc.get(f"/pc/status?token={token}").get_json()["state"] == "fixing"


def test_expired_fixar_token_refuses_everything(pc, pc_demo, clock):
    token, run_id = to_fixing(pc, pc_demo)
    propose(pc, token)
    clock.now += fixar.FIXAR_TTL_S + 1
    assert pc.get(f"/pc/status?token={token}").get_json() == {"state": "expired", "run_id": None}
    assert propose(pc, token, 2).status_code == 403
    assert decide(pc, token).status_code == 403
    assert log(pc, token, final_log([])).status_code == 403
    assert pc.get(f"/pc/fixar/status?token={token}").status_code == 404
    # körningen finns kvar, markerad som inte avslutad
    assert pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"]["state"] == "fixing"


# --- Pin skickar aldrig kommandon någon annanstans än till sidan ------------------------------------------------

def test_command_text_is_never_stored_or_logged(pc, pc_app, pc_demo, dagag_env):
    secret = "Restart-Service -Name SECRETMARKER -Force"
    token, run_id = to_fixing(pc, pc_demo)
    propose(pc, token, command=secret)
    decide(pc, token, ans="yes")
    log(pc, token, result_body(result="fixed"))
    log(pc, token, final_log([item(1)]))
    # visas i sidan så länge sessionen lever
    assert pc.get(f"/pc/fixar/status?token={token}").get_json()["proposals"][0]["command"] == secret
    # men finns inte i databasen (körningar och audit), rapportfilerna, körningens JSON eller TXT
    conn = db.connect()
    db.init(conn)
    try:
        dump = json.dumps([list(r) for r in conn.execute("SELECT * FROM runs")]) + \
            json.dumps([list(r) for r in conn.execute("SELECT * FROM audit_log")])
    finally:
        conn.close()
    assert "SECRETMARKER" not in dump
    for suffix in ("sammanfattning.txt", "results.json"):
        assert "SECRETMARKER" not in pc.get(f"/pc/runs/{run_id}/{suffix}").get_data(as_text=True)
    assert "SECRETMARKER" not in json.dumps(pc.get(f"/pc/runs/{run_id}.json").get_json())
    for f in (dagag_env.data / "reports").glob("*"):
        assert "SECRETMARKER" not in f.read_text(encoding="utf-8")
    # och den hamnar inte i /pc/status eller svaret på propose/answer/decide
    assert "SECRETMARKER" not in pc.get(f"/pc/status?token={token}").get_data(as_text=True)
    assert "SECRETMARKER" not in answer(pc, token).get_data(as_text=True)


def test_audit_rows_for_decisions(pc, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    propose(pc, token)
    decide(pc, token, ans="yes")
    conn = db.connect()
    db.init(conn)
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM audit_log WHERE action = 'pc.fixar.decide'")]
    finally:
        conn.close()
    (row,) = rows
    assert row["run_id"] == run_id and json.loads(row["details"]) == {"fix_id": "FIX_RESTART_SPOOLER", "risk": "low", "answer": "yes"}


def test_fixar_routes_are_404_when_conditions_fail(pc_dubar, clock, tmp_path):
    from dagag.pc.conditions import BoxState
    from dagag.web.app import create_app

    app = create_app(conditions=lambda addr: BoxState(False, None, None, None, "ingen kabel"), clock=clock, port=8080)
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    assert c.post("/pc/fixar/propose", json=proposal(), headers=th("x" * 43)).status_code == 404
    assert c.post("/pc/fixar/decide", json={"nonce": nonce(), "answer": "yes"}, headers={**H, **th("x" * 43)}).status_code == 404
    assert c.get("/pc/fixar/status?token=x").status_code == 404
    assert c.get("/pc/datorer").status_code == 404 and c.get("/pc/datorer.json").status_code == 404


# --- TXT och körningssidan ------------------------------------------------------------------------------------

def full_flow(pc, pc_demo, result="fixed"):
    token, run_id = to_fixing(pc, pc_demo)
    propose(pc, token)
    decide(pc, token, ans="yes")
    log(pc, token, result_body(result=result, error="finns kvar" if result == "still_there" else None))
    log(pc, token, final_log([item(1, result), item(2, "not_allowed", fix_id="FIX_REC_SERVICE_DISABLED", nonce=None,
                                                    answer=None, matches=["SVC_DISABLED_BITS"])],
                             invalid_entries=[{"id": "FIX_BAD", "reason": "parse"}], exit_code=0 if result == "fixed" else 1))
    return token, run_id


def test_txt_report_has_short_fixar_section(pc, pc_demo):
    _, run_id = full_flow(pc, pc_demo)
    txt = pc.get(f"/pc/runs/{run_id}/sammanfattning.txt").get_data(as_text=True)
    assert "\nF.I.X.A.R.\n----------\n" in txt
    assert "* Starta om utskriftskön (FIX_RESTART_SPOOLER): fixat" in txt
    assert "(FIX_REC_SERVICE_DISABLED): kräver IT (gjordes inte)" in txt
    assert "bibliotek 2026.12.03-1" in txt and "Ogiltig post (används inte): FIX_BAD parse" in txt
    assert "Ingen slutlogg" not in txt
    # sektionen är kort och ligger i den sparade rapportfilen också
    section = txt.split("F.I.X.A.R.\n----------\n")[1]
    assert len(section.splitlines()) <= 8
    reports = sorted(paths.reports_dir().glob("*.txt"))
    assert "F.I.X.A.R." in reports[-1].read_text(encoding="utf-8")


def test_txt_still_there_and_no_proposals(pc, pc_demo):
    _, run_id = full_flow(pc, pc_demo, "still_there")
    txt = pc.get(f"/pc/runs/{run_id}/sammanfattning.txt").get_data(as_text=True)
    assert "(FIX_RESTART_SPOOLER): finns kvar" in txt
    token, run2 = to_fixing(pc, pc_demo)
    log(pc, token, final_log([]))
    assert "Inga fixar föreslogs." in pc.get(f"/pc/runs/{run2}/sammanfattning.txt").get_data(as_text=True)


def test_run_json_and_report_files_carry_the_fixar_section(pc, pc_demo, dagag_env):
    _, run_id = full_flow(pc, pc_demo)
    view = pc.get(f"/pc/runs/{run_id}.json").get_json()
    assert view["fixar"]["state"] == "done" and len(view["fixar"]["items"]) == 1
    files = list((dagag_env.data / "reports").glob("*.json"))
    assert files and json.loads(files[0].read_text(encoding="utf-8"))["fixar"]["state"] == "done"


def test_run_json_fixar_hidden_from_other_client(pc, pc_app, pc_demo):
    _, run_id = full_flow(pc, pc_demo)
    other = pc_app.test_client()
    other.environ_base["REMOTE_ADDR"] = OTHER_IP
    assert other.get(f"/pc/runs/{run_id}.json").status_code == 404


def test_update_fixar_survives_a_purged_run(pc, pc_demo):
    from dagag.pc import store
    from dagag.reports import retention

    _, run_id = to_fixing(pc, pc_demo)
    conn = db.connect()
    db.init(conn)
    try:
        retention.purge(conn, all_runs=True)
        assert store.update_fixar(conn, run_id, {"offered": True, "state": "done", "items": [], "final": None}) is False
    finally:
        conn.close()


# --- historik per dator --------------------------------------------------------------------------------------

def test_computers_page_and_json(pc, pc_demo):
    assert pc.get("/pc/datorer").status_code == 200 and pc.get("/pc/datorer/").status_code == 200
    assert pc.get("/pc/datorer.json").get_json() == {"computers": []}
    _, run1 = full_flow(pc, pc_demo)
    t2 = pc.post("/pc/start", json={"os": "windows", "symptoms": ["all"]}, headers=H).get_json()["token"]
    other_demo = dict(pc_demo, computer="ANNAN-PC")
    run2 = pc.post("/pc/upload", json={"results": other_demo, "summary": ""}, headers=th(t2)).get_json()["run_id"]
    _, run3 = to_fixing(pc, pc_demo)  # F.I.X.A.R. valt men ej klart
    data = pc.get("/pc/datorer.json").get_json()["computers"]
    assert [c["name"] for c in data] == ["DEMO-PC01", "ANNAN-PC"] or [c["name"] for c in data] == ["ANNAN-PC", "DEMO-PC01"]
    demo = next(c for c in data if c["name"] == "DEMO-PC01")
    assert [r["run_id"] for r in demo["runs"]] == [run3, run1]  # nyaste först
    fixed_run = demo["runs"][1]
    assert fixed_run["overall"] == "FAILED" and fixed_run["fixar"]["fixed"] == ["Starta om utskriftskön"]
    assert fixed_run["fixar"]["counts"] == {"fixed": 1, "not_allowed": 1} and fixed_run["fixar"]["state"] == "done"
    assert demo["runs"][0]["fixar"] == {"offered": True, "state": "fixing", "fixed": [], "counts": {}}
    annan = next(c for c in data if c["name"] == "ANNAN-PC")
    assert annan["runs"][0]["run_id"] == run2 and annan["runs"][0]["fixar"]["offered"] is False


def test_computers_history_follows_the_run_access_rule(pc, pc_app, pc_demo, monkeypatch):
    """12b.8: bara samma klientadress och samma uppstart. Historiken är aldrig längre än anslutningen."""
    _, run_id = full_flow(pc, pc_demo)
    other = pc_app.test_client()
    other.environ_base["REMOTE_ADDR"] = OTHER_IP
    assert other.get("/pc/datorer.json").get_json() == {"computers": []}
    from dagag.pc import store
    monkeypatch.setattr(store, "_read_boot_id", lambda: "11111111-1111-1111-1111-111111111111")  # ny uppstart
    assert pc.get("/pc/datorer.json").get_json() == {"computers": []}
    assert pc.get(f"/pc/runs/{run_id}.json").status_code == 404  # samma regel som körningen


def test_computers_json_contains_no_commands_or_results_json(pc, pc_demo):
    full_flow(pc, pc_demo)
    text = pc.get("/pc/datorer.json").get_data(as_text=True)
    assert CMD not in text and "findings" not in text and "169.254" not in text


# --- webbsidans filer ------------------------------------------------------------------------------------------

def test_static_assets_cache_buster_matches_and_no_innerhtml():
    from pathlib import Path
    import dagag.web.app as app_mod

    root = Path(app_mod.__file__).resolve().parent / "static" / "pc"
    html = (root / "index.html").read_text(encoding="utf-8")
    versions = re.findall(r"\?v=([A-Za-z0-9]+)", html)
    assert len(versions) == 2 and versions[0] == versions[1] and versions[0] != "f1ick3r1"
    js = (root / "pc.js").read_text(encoding="utf-8")
    assert ".innerHTML" not in js and "insertAdjacentHTML" not in js  # CONTRACT 12b.6: ingen data från servern via innerHTML
    assert "isTrusted" in js and "/pc/fixar/decide" in js


def test_pose_images_used_by_fixar_panel_exist():
    from pathlib import Path
    import dagag.web.app as app_mod

    img = Path(app_mod.__file__).resolve().parent / "static" / "pc" / "img"
    for pose in ("waving", "pointing", "thinking", "worried", "thumbsup", "shrug"):  # animerade: GIF + första rutan
        assert (img / f"dagag-{pose}.gif").is_file()
        assert (img / f"dagag-{pose}-still.png").is_file()


def test_every_pose_named_in_pc_js_has_an_image_file():
    import re
    from pathlib import Path
    import dagag.web.app as app_mod

    root = Path(app_mod.__file__).resolve().parent / "static" / "pc"
    js = (root / "pc.js").read_text(encoding="utf-8")
    anim = set(re.findall(r"'(\w+)'", re.search(r"ANIM_POSES = new Set\(\[(.*?)\]\)", js).group(1)))
    assert {"waving", "pointing", "shrug", "thinking", "thumbsup", "worried", "reading", "laptop", "phone"} == anim
    for pose in anim:
        assert (root / "img" / f"dagag-{pose}.gif").is_file() and (root / "img" / f"dagag-{pose}-still.png").is_file()
    named = set(re.findall(r"mascot\('(\w+)'", js)) | set(re.findall(r"pose = '(\w+)'", js))
    for pose in named:
        assert (root / "img" / f"dagag-{pose}.{'gif' if pose in anim else 'png'}").is_file(), pose


# --- lägeshändelser (type "status") och -Check i startprogrammet ---------------------------------------------

def status(pc, token, stage, text="hej", **kw):
    return log(pc, token, {"type": "status", "stage": stage, "text": text, **kw})


@pytest.mark.parametrize("stage", list(fixar.STAGES))
def test_every_whitelisted_stage_is_accepted(pc, pc_demo, stage):
    token, _ = to_fixing(pc, pc_demo)
    assert status(pc, token, stage if stage != "nothing_to_fix" else "checking").status_code == 200
    if stage != "nothing_to_fix":
        assert status(pc, token, stage).status_code == 200


def test_waiting_admin_and_admin_declined_are_accepted_and_exposed(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    assert status(pc, token, "waiting_admin", "Väntar på admin-frågan").status_code == 200
    assert status(pc, token, "admin_declined", "Du sa nej").status_code == 200
    evs = pc.get(f"/pc/fixar/status?token={token}").get_json()["events"]
    assert [e["stage"] for e in evs] == ["waiting_admin", "admin_declined"]
    assert evs[0]["text"] == "Väntar på admin-frågan" and isinstance(evs[0]["at"], int)
    assert pc.get(f"/pc/status?token={token}").get_json()["state"] == "fixing"  # varken stänger eller avbryter


@pytest.mark.parametrize("body", [
    {"stage": "exploded", "text": "x"}, {"stage": "", "text": "x"}, {"stage": None, "text": "x"}, {"stage": ["done"], "text": "x"},
    {"stage": "DONE", "text": "x"}, {"text": "x"}, {"stage": "done", "text": 5}, {"stage": "done", "text": "x" * 201},
])
def test_status_validation(pc, pc_demo, body):
    token, _ = to_fixing(pc, pc_demo)
    assert log(pc, token, {"type": "status", **body}).status_code == 400
    assert pc.get(f"/pc/fixar/status?token={token}").get_json()["events"] == []


def test_status_text_limits_and_sanitizing(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    assert status(pc, token, "checking", "x" * 200).status_code == 200
    assert status(pc, token, "checking", "rad\x1b[31m ett\x07").status_code == 200
    assert status(pc, token, "checking", "").status_code == 200
    evs = pc.get(f"/pc/fixar/status?token={token}").get_json()["events"]
    assert len(evs[0]["text"]) == 200 and evs[1]["text"] == "rad[31m ett" and evs[2]["text"] == ""


def test_status_events_are_capped_newest_kept(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    for n in range(fixar.MAX_EVENTS + 5):
        assert status(pc, token, "checking", f"händelse {n}").status_code == 200
    evs = pc.get(f"/pc/fixar/status?token={token}").get_json()["events"]
    assert len(evs) == fixar.MAX_EVENTS and evs[0]["text"] == "händelse 5" and evs[-1]["text"] == f"händelse {fixar.MAX_EVENTS + 4}"


def test_status_needs_valid_token_and_client_ip(pc, pc_app, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    other = pc_app.test_client()
    other.environ_base["REMOTE_ADDR"] = OTHER_IP
    assert status(other, token, "checking").status_code == 403
    assert status(pc, "x" * 43, "checking").status_code == 403
    assert pc.post("/pc/fixar/log", json={"type": "status", "stage": "checking", "text": ""}).status_code == 403
    assert pc.get(f"/pc/fixar/status?token={token}").get_json()["events"] == []


def test_status_before_upload_is_refused(pc):
    token = start_fixar(pc).get_json()["token"]
    assert status(pc, token, "starting").status_code == 403


def test_status_events_keep_coming_after_the_final_log(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    log(pc, token, final_log([]))
    assert status(pc, token, "done", "Klart.").status_code == 200  # FIXAR skickar "done" efter slutloggen
    st = pc.get(f"/pc/fixar/status?token={token}").get_json()
    assert st["state"] == "done" and st["events"][-1]["stage"] == "done"


def test_nothing_to_fix_closes_the_session_with_an_empty_final(pc, pc_app, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    status(pc, token, "starting")
    assert status(pc, token, "nothing_to_fix", "Inget att fixa automatiskt.").status_code == 200
    assert pc.get(f"/pc/status?token={token}").get_json() == {"state": "done", "run_id": run_id}
    assert pc_app.hooks[-1] == "done"
    st = pc.get(f"/pc/fixar/status?token={token}").get_json()
    assert st["state"] == "done" and st["final"]["items"] == [] and st["final"]["nothing_to_fix"] is True
    fx = pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"]
    assert fx["state"] == "done" and fx["items"] == [] and fx["final"]["exit_code"] == 0
    assert "Inga fixar föreslogs." in pc.get(f"/pc/runs/{run_id}/sammanfattning.txt").get_data(as_text=True)
    # inga förslag efter det
    assert propose(pc, token).status_code == 403


def test_real_final_log_may_replace_the_empty_one_after_nothing_to_fix(pc, pc_demo):
    token, run_id = to_fixing(pc, pc_demo)
    status(pc, token, "nothing_to_fix", "Inget att fixa automatiskt.")
    assert log(pc, token, final_log([])).status_code == 200  # FIXAR utan -Check skickar sin egen slutlogg
    fx = pc.get(f"/pc/runs/{run_id}.json").get_json()["fixar"]
    assert fx["final"]["library"]["version"] == "2026.12.03-1" and "nothing_to_fix" not in fx["final"]
    assert log(pc, token, final_log([])).status_code == 403  # men bara den enda gången


def test_nothing_to_fix_does_not_close_when_proposals_exist(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    propose(pc, token)
    status(pc, token, "nothing_to_fix", "fel läge")
    assert pc.get(f"/pc/status?token={token}").get_json()["state"] == "fixing"


def test_other_statuses_never_close_the_session(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    for stage in ("starting", "checking", "proposals", "waiting_answer", "running", "verifying", "done", "error"):
        status(pc, token, stage)
    assert pc.get(f"/pc/status?token={token}").get_json()["state"] == "fixing"


def test_log_rejects_unknown_type_message(pc, pc_demo):
    token, _ = to_fixing(pc, pc_demo)
    assert log(pc, token, {"type": "bogus"}).status_code == 400


def fixar_block(lang="sv"):
    return win(fixar=True, lang=lang).replace("\r\n", "\n").split("# 5. F.I.X.A.R.")[1]


def test_launcher_runs_check_before_any_runas():
    text = fixar_block()
    assert text.index("'-Check'") < text.index("-Verb RunAs")
    assert text.count("-Verb RunAs") == 1
    # RunAs finns bara i grenen för utgångskod 11 (något att fixa), aldrig vid 10 (inget) eller annat
    before = text[:text.index("-Verb RunAs")]
    assert "$chkCode -eq 10" in before and "elseif ($chkCode -ne 11)" in before
    branch10 = before[before.index("$chkCode -eq 10"):before.index("elseif ($chkCode -ne 11)")]
    assert "RunAs" not in branch10 and "Start-Process" not in branch10 and "FIX_" not in branch10.replace("Inget att fixa", "")


def test_launcher_posts_status_events_with_token_header():
    text = fixar_block()
    assert "'/fixar/log'" in text and "'X-Dagag-Token' = $token" in text
    for stage in ("waiting_admin", "admin_declined", "error"):
        assert f"Send-FixStatus '{stage}'" in text
        assert stage in fixar.STAGES
    # UAC avvisad: händelse, sedan körning utan admin i samma fönster
    assert text.index("Send-FixStatus 'admin_declined'") < text.index("& powershell.exe @fixList\n")
    assert "-PassThru" in text and "$proc.ExitCode" in text  # utgångskoden efter det upphöjda anropet skrivs ut


def test_launcher_not_elevated_when_admin_not_needed():
    text = fixar_block()
    assert "needs_admin" in text and "if ($needAdmin)" in text
    assert text.index("if ($needAdmin)") < text.index("-Verb RunAs") < text.index("if (-not $fixRan)")


def test_launcher_fixar_text_has_no_unfilled_placeholders_in_both_languages():
    for lang in ("sv", "en"):
        t = win(fixar=True, lang=lang)
        assert not re.search(r"@@[A-Z_]+@@", t)
        assert ("Nothing to fix" if lang == "en" else "Inget att fixa") in t


def test_ask_page_layout_never_hidden_by_status_bar():
    from pathlib import Path
    import dagag.web.app as app_mod

    css = (Path(app_mod.__file__).resolve().parent / "static" / "pc" / "pc.css").read_text(encoding="utf-8")
    height = int(re.search(r"\.flow\{[^}]*height:(\d+)px", css).group(1))
    # scenen är 800 px hög: vyn börjar 26 px ner, flikraden är 54 px, marginalen 14 px, statusraden börjar vid 744 px
    assert 26 + 54 + 14 + height <= 744
