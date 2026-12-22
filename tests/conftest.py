import json

import pytest

from app.case_loader import load_panel


@pytest.fixture(scope="session")
def panel():
    return load_panel()


def advocate_json(name: str, closing_words: int = 40, points: int = 3) -> str:
    return json.dumps({
        "advocate": name,
        "position": f"{name} holds a position, in one sentence.",
        "points": [{"claim": f"claim {i}", "facts": f"fact {i}"} for i in range(points)],
        "strongest_point_against": {"point": "the other side's best point", "answer": "an answer"},
        "doubt": "an unclear fact",
        "closing": " ".join(["word"] * closing_words),
    })


def judge_json(name: str, verdict="JUSTIFIED", reasons: int = 2) -> str:
    return json.dumps({
        "judge": name,
        "verdict": verdict,
        "main_principle": "a principle from the profile",
        "reasons": [{"reason": f"reason {i}", "facts": f"fact {i}"} for i in range(reasons)],
        "strongest_objection": {"objection": "an objection", "answer": "an answer"},
        "doubt": "the assumption that would flip it",
    })
