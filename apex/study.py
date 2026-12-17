"""Frozen protocol A. No strategy selection or promotion from this report."""
import json
import math
import random
from itertools import accumulate

from .archive import digest, read
from .market import PAIRS
from .replay import STRATEGIES, simulate
from .storage import publish
from .validation import holm, split, summarize


def block_test(changes, block, draws=2000):
    n = len(changes)
    if n < 10 * block or block < 1 or not all(map(math.isfinite, changes)):
        raise ValueError("Insufficient valid returns")
    target = math.fsum(changes)
    if target <= 0:
        return 1.0
    mean = target / n
    sums = list(accumulate((x - mean for x in changes * 2), initial=0.0))
    rng = random.Random(42)
    exceed = 1
    for _ in range(draws):
        total = 0
        for i in range(0, n, block):
            k = rng.randrange(n)
            total += sums[k + min(block, n-i)] - sums[k]
        exceed += total >= target
    return exceed / (draws + 1)


def passive(open_price, close, stress):
    friction = 0.0007 * stress
    fee = 0.001 * stress
    return close * (1-friction) * (1-fee) / (open_price * (1+friction) * (1+fee)) - 1


def metrics(sim, rows, first, stop, stress):
    changes = sim["returns"].copy()
    equity = 10000 * (1 + sim["net_marked_return"])
    reserve = sim["open_units"] * rows[stop-1][4] * (1-(1-0.0007*stress)*(1-0.001*stress))
    changes[-1] -= reserve / equity * (1 + changes[-1])
    net = math.prod(1+x for x in changes) - 1
    if not math.isclose(10000*(1+net), equity-reserve, rel_tol=1e-10):
        raise ValueError("Return reconciliation")
    peak = value = 1.0
    worst = 0
    for r in changes:
        value *= 1+r
        peak = max(peak, value)
        worst = max(worst, 1-value/peak)
    stats = summarize(dict(sim, returns=changes), rows, first, stop)
    stats["sharpe_hour"] = stats.pop("sharpe_minute")
    stats["sortino_hour"] = stats.pop("sortino_minute")
    stats["fills_per_hour"] /= 60
    stats.update(net=net, drawdown=worst, exit_reserve=reserve, fees=sim["fees"],
                 exposure=sim["mean_exposure"], turnover=sim["turnover"],
                 fills=len(sim["fills"]), decisions=sim["reasons"],
                 calmar=math.expm1(math.log1p(net)*8760/len(changes))/worst if worst else None,
                 passive_net=passive(rows[first][1], rows[stop-1][4], stress))
    return stats, changes


def study(history):
    storage = history.storage
    folder = storage.root / "reports"
    folder.mkdir(exist_ok=True)
    path = folder / "study-A.json"
    seal = storage.data / "study-A.json"
    if seal.exists():
        metadata = json.loads(seal.read_text())
        report = json.loads(path.read_text())
        if digest(report) != metadata["report"]:
            raise ValueError("Modified result")
        return metadata
    storage.admit()
    report = dict(protocol="A", eligible_for_activation=False, folds=[], inputs={})
    tests = []
    for start, stop in ((90, 150), (150, 210), (210, 270), (270, 360)):
        for pair in PAIRS:
            rows = read(history, pair, 0, stop)
            report["inputs"][f"{pair}-{stop}"] = digest(rows)
            train, scores = split(len(rows), start*24, len(rows))
            for strategy in STRATEGIES:
                for stress in (1, 2):
                    sim = simulate(pair, rows, strategy, scores.start, scores.stop, stress)
                    stats, changes = metrics(sim, rows, scores.start, scores.stop, stress)
                    stats.update(pair=pair, strategy=strategy, stress=stress, prior=len(train),
                                 start=rows[scores.start][0], end=rows[-1][0], final=stop == 360)
                    report["folds"].append(stats)
                    if stop == 360 and strategy != "cash" and stress == 1:
                        stats["p_values"] = [block_test(changes, b) for b in (24, 72)]
                        tests.append(stats)
    adjusted = holm([max(s["p_values"]) for s in tests])
    for stats, p in zip(tests, adjusted):
        stats["adjusted_p"] = p
    metadata = dict(report=digest(report), comparisons=len(tests), scenarios=len(report["folds"]),
                    significant=sum(p <= 0.05 for p in adjusted))
    publish(path, json.dumps(report, allow_nan=False).encode())
    publish(seal, json.dumps(metadata).encode())
    return metadata
