"""Protocol B blends. Research artifacts cannot authorize paper fills."""
import json
import math

import numpy as np

from .archive import MODEL_START, digest, read
from .market import PAIRS
from .models import HORIZON, fit, labels, predict, prepare, score
from .replay import STRATEGIES, simulate
from .storage import publish
from .study import block_test, metrics
from .validation import holm

NAMES = ("logistic", "forest", "equal", "adaptive")


def weights(training):
    x, y, zones = training
    # Last fifth of training is chronological calibration for blending only.
    cut = len(y)*4//5
    inner = fit(x[:cut-HORIZON], y[:cut-HORIZON])
    preds = predict(inner, x[cut:])
    result = {}
    for regime in sorted(set(zones[cut:])):
        mask = zones[cut:] == regime
        if mask.sum() < 40:
            continue
        losses = np.array([np.mean((preds[m][mask,0]-y[cut:][mask,0])**2)
                           for m in NAMES[:2]])
        relative = np.exp(-10*(losses-losses.min()))
        result[str(regime)] = float(relative[0]/relative.sum())
    return result


def combine(predictions, zones, learned):
    left, right = predictions["logistic"], predictions["forest"]
    w = np.array([learned.get(z, 0.5) for z in zones]).reshape(-1,1)
    return dict(logistic=left, forest=right, equal=(left+right)/2,
                adaptive=w*left+(1-w)*right)


def allocation(expected, volatility, uncertainty, correlation):
    """Research-only inverse volatility weights. Unallocated capital stays cash."""
    if (set(expected) != set(PAIRS) or not math.isfinite(correlation)
            or not -1 <= correlation <= 1):
        return dict.fromkeys(PAIRS, 0.0)
    scores = {}
    for p in PAIRS:
        edge, sd, error = expected[p], volatility[p], uncertainty[p]
        if not all(map(math.isfinite, (edge, sd, error))) or sd <= 0 or not 0 <= error <= 1:
            return dict.fromkeys(PAIRS, 0.0)
        scores[p] = max(0, edge-0.0034)*(1-error)/sd
    total = sum(scores.values())
    cap = 0.074 if abs(correlation) >= 0.5 else 0.098
    if not total or not math.isfinite(total):
        return dict.fromkeys(PAIRS, 0.0)
    return {p:min(0.049, cap*s/total)*min(1, 0.003/volatility[p])*(1-uncertainty[p])
            for p,s in scores.items()}


def trial(series, pair, day):
    rows = series[0]
    first = day*24+24
    stop = len(rows)
    predictions, _, zones, training = prepare(series, day*24)
    learned = weights(training)
    forecasts = combine(predictions, zones, learned)
    truth = labels(rows, first, stop)
    baseline = score(predictions["prevalence"], truth)
    result = dict(pair=pair, training_days=day, weights=learned, baseline=baseline,
                  controls={}, candidates={}, input=digest(series))
    for name in STRATEGIES:
        sim = simulate(pair, rows, name, first, stop)
        result["controls"][name] = metrics(sim, rows, first, stop, 1)[0]["net"]
    for name, values in forecasts.items():
        scores = score(values, truth)
        scores["regime_brier"] = {str(z):float(np.mean((values[zones==z,0]-truth[zones==z,0])**2))
                                  for z in set(zones)}
        for level in (1,2):
            targets = {first+i:bool(v[0] >= 0.65 and v[1] > 0.0034*level
                                    and zones[i] not in ("abnormal","thin","uncertain"))
                       for i,v in enumerate(values)}
            sim = simulate(pair, rows, name, first, stop, stress=level, targets=targets)
            summary, changes = metrics(sim, rows, first, stop, level)
            scores["base" if level == 1 else "stress"] = summary
            if day == 300 and level == 1:
                scores["p"] = max(block_test(changes, k) for k in (24,72))
        result["candidates"][name] = scores
    return result


def evaluate(history):
    storage = history.storage
    folder = storage.root / "reports"
    folder.mkdir(exist_ok=True)
    path = folder / "study-B.json"
    seal = storage.data / "study-B.json"
    if seal.exists():
        metadata = json.loads(seal.read_text())
        if digest(json.loads(path.read_text())) != metadata["report"]:
            raise ValueError("Modified study B")
        return metadata
    reports = []
    for day in (180,240,300):
        storage.admit()
        rows = [read(history, pair, 0, day+60, MODEL_START) for pair in PAIRS]
        for i,pair in enumerate(PAIRS):
            reports.append(trial((rows[i], rows[1-i]), pair, day))
    tests = [fold["candidates"][name] for fold in reports[-2:] for name in NAMES]
    for stats, p in zip(tests, holm([s["p"] for s in tests])):
        stats["adjusted_p"] = p
    qualified = []
    for name in NAMES:
        checks = []
        for fold in reports:
            s = fold["candidates"][name]
            checks.append(s["base"]["net"] > max(fold["controls"].values())
                          and s["stress"]["net"] > 0 and s["base"]["drawdown"] <= 0.05
                          and s["brier"] < fold["baseline"]["brier"]
                          and s.get("adjusted_p", 0) <= 0.05)
        if all(checks):
            qualified.append(name)
    metadata = dict(report=digest(reports), shadow_candidates=qualified,
                    tests=len(tests), significant=sum(s["adjusted_p"] <= 0.05 for s in tests))
    publish(path, json.dumps(reports, allow_nan=False).encode())
    publish(seal, json.dumps(metadata).encode())
    return metadata
