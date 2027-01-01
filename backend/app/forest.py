"""Train in sklearn. Persist only numerical trees, never Python objects."""

import json
import math
import struct
import time
from collections.abc import Callable
from importlib import import_module, metadata
from statistics import fmean, pstdev
from typing import Any

from app.dataset import Sample, dataset
from app.detection import SCHEMA, features
from app.synthetic import digest
from app.telemetry import Signal


def ratio(n: int, d: int) -> float | None:
    return n / d if d else None


def metrics(y: list[bool], pred: list[bool]) -> dict[str, Any]:
    tp = tn = fp = fn = 0
    for expected, actual in zip(y, pred, strict=True):
        if expected:
            if actual:
                tp += 1
            else:
                fn += 1
        elif actual:
            fp += 1
        else:
            tn += 1
    return dict(
        n=len(y),
        positive=sum(y),
        tp=tp,
        tn=tn,
        fp=fp,
        fn=fn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
        fpr=ratio(fp, tn + fp),
        fnr=ratio(fn, tp + fn),
        balanced=(tp / (tp + fn) + tn / (tn + fp)) / 2 if tp + fn and tn + fp else None,
    )


def path(n: int) -> float:
    return 2 * (math.log(n - 1) + 0.5772156649015329) - 2 * (n - 1) / n if n > 2 else float(n == 2)


def score(model: dict[str, Any], values: dict[str, float]) -> float:
    if list(values) != model["features"] or not all(math.isfinite(v) for v in values.values()):
        raise ValueError("Incompatible features")
    x = [struct.unpack("f", struct.pack("f", v))[0] for v in values.values()]
    total = 0.0
    for tree in model["trees"]:
        index = 0
        for depth in range(16):
            left, right, feature, threshold, count = tree[index]
            if left == -1:
                total += depth + path(count)
                break
            index = left if x[feature] <= threshold else right
        else:
            raise ValueError("Tree depth limit")
    return float(2 ** (-total / (len(model["trees"]) * path(model["samples"]))))


def restore(raw: str, checksum: str) -> dict[str, Any]:
    if not 1 <= len(raw) <= 4000000 or digest(raw) != checksum:
        raise ValueError("Model integrity")
    data: dict[str, Any] = json.loads(raw)
    if data["schema"] != SCHEMA:
        raise ValueError("Schema mismatch")
    for key, policy in (("behaviour", False), ("policy", True)):
        m = data[key]
        if (
            m["features"] != list(features([], policy))
            or not 1 <= len(m["trees"]) <= 96
            or m["samples"] != 128
            or not 0 <= m["threshold"] <= 1
        ):
            raise ValueError("Incompatible forest")
        for tree in m["trees"]:
            if not 1 <= len(tree) <= 255:
                raise ValueError("Invalid tree")
            for i, (a, b, j, t, n) in enumerate(tree):
                if not (
                    1 <= n <= 128
                    and math.isfinite(t)
                    and (
                        (a == b == -1 and j == -2)
                        or (i < a < len(tree) and i < b < len(tree) and 0 <= j < len(m["features"]))
                    )
                ):
                    raise ValueError("Invalid node")
        score(m, features([], policy))
    return data


def train(seed: int, trees: int, progress: Callable[[str], None]) -> tuple[str, dict[str, Any]]:
    start = time.perf_counter()
    parts, info = dataset(seed)
    extraction = (time.perf_counter() - start) * 1000
    progress("FITTING")
    forest = import_module("sklearn.ensemble").IsolationForest
    frozen: dict[str, Any] = {"schema": SCHEMA}
    report: dict[str, Any] = dict(
        dataset=info,
        extraction_ms=extraction,
        versions={k: metadata.version(k) for k in ("scikit-learn", "numpy", "scipy")},
        algorithm="Isolation Forest",
        seed=seed,
        samples=128,
        jobs=1,
    )
    for key in ("behaviour", "policy"):
        progress("VALIDATING_" + key.upper())

        def vector(r: Sample) -> dict[str, float]:
            return r.vector if key == "behaviour" else r.policy

        x = [list(vector(r).values()) for r in parts["train"]]
        columns = list(vector(parts["train"][0]))
        val = [list(vector(r).values()) for r in parts["validation"]]
        y = [r.positive for r in parts["validation"]]
        trials = []
        best = -1.0
        chosen = None
        for count in (trees // 2, trees):
            estimator = forest(
                n_estimators=count,
                max_samples=128,
                random_state=seed,
                n_jobs=1,
                contamination="auto",
            )
            estimator.fit(x)
            scores = [float(-s) for s in estimator.score_samples(val)]
            candidates = []
            for t in sorted(set(scores), reverse=True):
                stat = metrics(y, [s >= t for s in scores])
                candidates.append((stat["f1"] or 0.0, t))
            quality, threshold = max(candidates)
            trials.append(dict(trees=count, f1=quality, threshold=threshold))
            if quality > best:
                chosen = (estimator, threshold, scores)
                best = quality
        if not chosen:
            raise ValueError("No candidate")
        estimator, threshold, scores = chosen
        numerical = []
        for item in estimator.estimators_:
            tree = item.tree_
            numerical.append(
                list(
                    zip(
                        tree.children_left.tolist(),
                        tree.children_right.tolist(),
                        tree.feature.tolist(),
                        tree.threshold.tolist(),
                        tree.n_node_samples.tolist(),
                        strict=True,
                    )
                )
            )
        reference = {
            c: dict(mean=fmean(col), sd=pstdev(col), low=min(col), high=max(col))
            for c, col in zip(columns, zip(*x, strict=True), strict=True)
        }
        model = dict(
            features=columns, samples=128, threshold=threshold, trees=numerical, reference=reference
        )
        error = max(
            abs(score(model, vector(r)) - s)
            for r, s in zip(parts["validation"], scores, strict=True)
        )
        if error > 1e-9:
            raise ValueError("Scoring parity")
        frozen[key] = model
        report[key] = dict(
            candidates=trials,
            threshold=threshold,
            trees=len(numerical),
            features=columns,
            parity_error=error,
            reference=reference,
        )
    raw = json.dumps(frozen, separators=(",", ":"), allow_nan=False)
    restore(raw, digest(raw))
    report.update(size=len(raw), duration_ms=(time.perf_counter() - start) * 1000)
    return raw, report


def explain(model: dict[str, Any], v: dict[str, float]) -> list[dict[str, Any]]:
    results = []
    for k, value in v.items():
        ref = model["reference"][k]
        delta = abs(value - ref["mean"])
        if delta:
            results.append(
                dict(
                    feature=k,
                    value=value,
                    **ref,
                    deviation=delta / ref["sd"] if ref["sd"] else None,
                )
            )
    return sorted(
        results,
        key=lambda r: r["deviation"] if r["deviation"] is not None else math.inf,
        reverse=True,
    )[:4]


def decision(
    rows: list[Signal], hits: list[dict[str, Any]], model: dict[str, Any] | None
) -> dict[str, Any]:
    v = features(rows)
    security = [r for r in hits if r["group"] != "health"]
    n = int(v["calls"])
    history = (
        "NO_ACTIVITY"
        if not n
        else "INSUFFICIENT_HISTORY"
        if n < 3
        else "UNAVAILABLE"
        if not model
        else "SCORED"
    )
    raw = score(model, v) if model and history == "SCORED" else None
    threshold = model["threshold"] if model else None
    unusual = raw is not None and threshold is not None and raw >= threshold
    priority = max([60 if r["severity"] == "high" else 35 for r in security], default=0)
    if unusual and raw is not None and threshold is not None:
        priority = max(priority, 40 + round(35 * (raw - threshold) / (1 - threshold or 1)))
    if priority:
        priority += (
            10 * any(e.extra.level == "RESTRICTED" for e in rows)
            + 10
            * any(
                e.outcome in ("FOUND", "EXECUTED") and e.extra.level == "RESTRICTED" for e in rows
            )
            + 5 * any(r["observed"] > r["threshold"] for r in security)
        )
    return dict(
        vector=v,
        hits=hits,
        score=raw,
        threshold=threshold,
        anomaly=unusual if raw is not None else None,
        status=history,
        detector_version="history-2",
        coverage=dict(
            calls=n,
            minimum=3,
            intervals=max(n - 1, 0),
            resource_keys=n - int(v["unknown_key"]),
            teams=sum(o.extra.team is not None for o in rows if o.category == "operation"),
            level=n - int(v["unknown"]),
            timing_available=n >= 2,
        ),
        rules=bool(security),
        combined=True
        if security
        else unusual
        if raw is not None
        else False
        if hits and not n
        else None,
        priority=min(100, priority),
        context=explain(model, v) if model and raw is not None else [],
        schema_version=SCHEMA,
    )


def evaluate(raw: str, checksum: str, report: dict[str, Any]) -> dict[str, Any]:
    model = restore(raw, checksum)
    parts, info = dataset(report["seed"])
    if info != report["dataset"]:
        raise ValueError("Changed data")
    rows = parts["test"]
    y = [r.positive for r in rows]
    timings: dict[str, float] = {}
    predictions: dict[str, list[bool]] = {}
    values: dict[str, list[float]] = {}
    start = time.perf_counter()
    from app.detection import indicators

    predictions["rules"] = [bool(indicators(r.evidence)) for r in rows]
    timings["rules"] = (time.perf_counter() - start) * 1000 / len(y)
    for name in ("behaviour", "policy"):
        start = time.perf_counter()
        values[name] = [
            score(model[name], r.vector if name == "behaviour" else r.policy) for r in rows
        ]
        predictions[name] = [x >= model[name]["threshold"] for x in values[name]]
        timings[name] = (time.perf_counter() - start) * 1000 / len(y)
    start = time.perf_counter()
    predictions["hybrid"] = [
        a or b for a, b in zip(predictions["rules"], predictions["behaviour"], strict=True)
    ]
    timings["hybrid"] = (
        timings["rules"] + timings["behaviour"] + (time.perf_counter() - start) * 1000 / len(y)
    )
    output: dict[str, Any] = {}
    for name, pred in predictions.items():
        errors = []
        for wrong in (True, False):
            for i in [i for i in range(len(y)) if pred[i] == wrong and y[i] != wrong][:4]:
                r = rows[i]
                errors.append(
                    dict(
                        run=r.run,
                        family=r.family,
                        error="FP" if wrong else "FN",
                        score=values["behaviour"][i],
                        rules=[h["id"] for h in r.hits],
                    )
                )
        groups = {}
        for family in sorted({r.family for r in rows}):
            idx = [i for i, r in enumerate(rows) if r.family == family]
            groups[family] = metrics([y[i] for i in idx], [pred[i] for i in idx])
        output[name] = dict(**metrics(y, pred), ms=timings[name], examples=errors, families=groups)
    curve = []
    for t in sorted(set(values["behaviour"]), reverse=True):
        stat = metrics(y, [x >= t for x in values["behaviour"]])
        curve.append(dict(threshold=t, precision=stat["precision"], recall=stat["recall"]))
    return dict(origin="fixture", dataset=info["version"], results=output, curve=curve)
