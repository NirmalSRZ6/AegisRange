from app.dataset import dataset
from app.detection import indicators, window
from app.forest import decision
from app.review import challenge
from app.telemetry import Metadata, Signal


def test_short_history_and_rules() -> None:
    e = Signal(
        uid="a",
        category="operation",
        source="Fixture",
        correlation="one",
        action="read_document",
        outcome="BLOCKED",
        extra=Metadata(level="RESTRICTED"),
    )
    assert decision([], [], None)["status"] == "NO_ACTIVITY"
    d = decision([e], indicators([e]), {"threshold": 0.5})
    assert d["anomaly"] is None and d["combined"] and d["score"] is None
    e.extra.level = None
    d = decision([e, e], [], {"threshold": 0.5})
    assert d["combined"] is None and d["coverage"]["level"] == 0
    assert decision([e, e, e], [], None)["status"] == "UNAVAILABLE"


def test_new_sequences() -> None:
    old, _ = dataset(2028)
    patterns = {tuple(o.action for o in r.evidence) for rows in old.values() for r in rows}
    holdout = challenge()
    assert not patterns.intersection(tuple(o.action for o in seq) for _, seq in holdout)
    assert len({r[0].correlation for _, r in holdout}) == len(holdout)
    assert all(len(window(seq)) == len(seq) for _, seq in holdout)
