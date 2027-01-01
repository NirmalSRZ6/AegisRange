import pytest

from app.intent import select_rows
from app.investigator import Answer, Fact, validate


def test_focus_before_limit() -> None:
    rows = [dict(kind="operation", decision="ALLOW", key=f"SYN-{n:04d}") for n in range(14)]
    rows.append(dict(kind="alert_record", detector="R11.v1"))
    assert select_rows(rows, "Which detector matched R11?") == [rows[-1]]
    assert select_rows(rows, "Which was the last key?") == [rows[-2]]
    assert not select_rows(rows, "Which key was used?")
    assert not select_rows(rows, "What happened to SYN-8811?")
    assert not select_rows(rows, "Which bank account was denied?")
    assert select_rows(rows, "Which key was used on the second operation?") == [rows[1]]


def test_matching_irrelevant() -> None:
    context = {
        "E1": dict(
            evidence="id",
            record="r",
            kind="operation",
            source="Fixture",
            utc="t",
            outcome="BLOCKED",
            decision="DENY",
        )
    }
    a = Answer(
        facts=[Fact(ref="E1", field="decision", value="DENY")],
        interpretation="none",
        recommendation="none",
    )
    with pytest.raises(ValueError, match="Irrelevant"):
        validate(a, context, "What outcome?")
    assert validate(a, context, "Which decision?")["requested"] == "decision"
    with pytest.raises(ValueError):
        validate(
            a.model_copy(update={"recommendation": "review detector"}),
            context,
            "Which decision should I review?",
        )
    with pytest.raises(ValueError):
        validate(a.model_copy(update={"facts": a.facts * 2}), context, "Which decision?")
