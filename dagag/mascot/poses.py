"""Maskotens poser och vilken pose som hör till vilken situation (CONTRACT.md sektion 13).

Det här är den enda platsen som väljer pose. Webben använder namnen som filnamn
(`dagag-<namn>.png`), CLI:t använder dem för att välja förrenderad bild i `mascot/ansi.py`.
"""

from __future__ import annotations

POSE_NAMES: tuple[str, ...] = (
    "happy", "excited", "content", "sad", "distressed", "uncomfortable", "embarrassed",
    "mischievous", "angry", "furious", "furious-2", "pained", "serious", "shy", "annoyed",
    "surprised", "surprised-2", "exhausted", "exhausted-2", "haughty", "cruel", "evil",
    "pout", "scared", "pout-2", "bored", "silly", "sneezing", "laughing", "relieved",
    "crying", "fake-smile", "puffed-up", "uptight", "shocked", "sick", "shocked-2",
    "crazed", "confused", "confident", "tough", "intimidating", "arrogant", "glee",
    "skeptical", "thoughtful", "wistful", "distrustful",
)

DEFAULT_POSE = "content"

# Situation -> pose (tabellen i sektion 13).
SITUATION_POSE: dict[str, str] = {
    "ok": "happy",
    "degraded": "uncomfortable",
    "failed": "distressed",
    "running": "thoughtful",
    "no_run": "thoughtful",
    "no_link": "confused",
    "status": "content",
    "login": "content",
    "help": "confident",
    "action": "confident",
    "pc_menu": "confident",
    "pc_waiting": "thoughtful",
    "dubar_ok": "happy",
    "dubar_warning": "uncomfortable",
    "dubar_error": "distressed",
    "purge_done": "relieved",
}

OVERALL_SITUATION = {"OK": "ok", "DEGRADED": "degraded", "FAILED": "failed"}


def pose_for(situation: str) -> str:
    """Pose för en situation. Okänd situation ger `content`."""
    return SITUATION_POSE.get(situation, DEFAULT_POSE)


def situation_for_overall(overall: str, root_cause: str | None = None) -> str:
    """Situation för ett diagnosresultat. Urdragen kabel (länk FAIL) räknas som `no_link`."""
    if overall == "FAILED" and root_cause == "link":
        return "no_link"
    return OVERALL_SITUATION.get(overall, "no_run")


def pose_for_overall(overall: str, root_cause: str | None = None) -> str:
    return pose_for(situation_for_overall(overall, root_cause))
