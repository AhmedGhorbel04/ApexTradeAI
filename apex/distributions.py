"""S1. Frozen development comparison of paired variance and distribution losses."""
import math

import numpy as np

from .archive import HOUR, MODEL_START, digest, read
from .catalog import candidate, catalog, preflight, record
from .market import PAIRS
from .validation import holm

SPLIT = 180*24
HORIZON = 6
WARMUP = 48
HURDLE = 0.0034
METRICS = ("qlike", "crps", "brier")
DRAWS = 2000


def specification(pair):
    return candidate(pair, 180, dict(family="empirical_return", horizon_hours=HORIZON,
        stride_hours=HORIZON, warmup_hours=WARMUP, persistence=0.94, drift=0,
        scales=["fixed", "ewma"], hurdle=HURDLE))


def reconstruct(closes, split, original):
    """Index i uses the return ending at close i. Its label starts after that close."""
    if (not np.isfinite(closes).all() or min(closes)<=0 or
            not WARMUP+2*HORIZON<=split<len(closes)-HORIZON):
        raise ValueError("Invalid return series")
    logs = np.log(closes)
    squares = np.diff(logs)**2
    variance = np.empty(len(logs))
    variance[0] = squares[0]
    for i, value in enumerate(squares, 1):
        variance[i] = 0.94*variance[i-1]+0.06*value
    scale = np.sqrt(HORIZON*variance)
    starts = np.arange(split, len(logs)-HORIZON, HORIZON)
    target = np.array([squares[i:i+HORIZON].sum() for i in starts])
    rolling = np.array([squares[i-24:i].sum()/4 for i in starts])
    forecasts = np.column_stack((rolling, HORIZON*variance[starts]))
    if min(scale[WARMUP:])<=0 or min(target)<=0 or forecasts.min()<=0:
        raise ValueError("Degenerate variance")
    ratio = target[:, None]/forecasts
    losses = ratio-np.log(ratio)-1
    if (len(starts)!=original["n"] or (losses[:,1]<losses[:,0]).sum()!=original["ewma_wins"]
            or not np.allclose(losses.mean(axis=0), [original["rolling"], original["ewma"]],
                               atol=1e-12, rtol=0)):
        raise ValueError("P1 loss mismatch")
    return logs, scale, starts, losses


def score(samples, actual):
    """Empirical CRPS via sorted ranks, avoiding a quadratic distance matrix."""
    n = len(samples)
    if not n or not np.isfinite(samples).all() or not math.isfinite(actual):
        raise ValueError("Invalid distribution")
    ordered = np.sort(samples)
    lower, median, upper = np.quantile(ordered, [0.05, 0.5, 0.95]).tolist()
    half_distance = np.dot(2*np.arange(n)+1-n, ordered)/(n*n)
    prob = float(np.mean(ordered>HURDLE))
    return dict(q05=lower, q50=median, q95=upper, expected=float(ordered.mean()),
                lower_mean=float(ordered[ordered<=lower].mean()), p_clear=prob,
                covered=bool(lower<=actual<=upper), brier=(prob-int(actual>HURDLE))**2,
                crps=float(np.mean(np.abs(ordered-actual))-half_distance))


def evaluate(logs, scale, starts, losses):
    training = np.arange(WARMUP, starts[0]-HORIZON, HORIZON)
    returns = logs[training+HORIZON]-logs[training]
    standardized = returns/scale[training]
    fixed = np.expm1(returns)
    rows = []
    for i, (rolling, ewma) in zip(starts, losses.tolist(), strict=True):
        samples = np.expm1(standardized*scale[i])
        change = math.expm1(logs[i+HORIZON]-logs[i])
        rows.append(dict(cutoff_ms=MODEL_START+(int(i)+1)*HOUR, change=change,
                         fixed=dict(qlike=rolling, **score(fixed, change)),
                         scaled=dict(qlike=ewma, **score(samples, change))))
    averages = {name:{metric:float(np.mean([r[name][metric] for r in rows]))
                      for metric in (*METRICS, "covered")} for name in ("fixed", "scaled")}
    return dict(training=len(training), rows=rows, averages=averages)


def contrast(differences):
    """Positive means loss fell. Resample whole pairs in contiguous circular blocks."""
    n = len(differences)
    if n<28 or not np.isfinite(differences).all():
        raise ValueError("Invalid paired scores")
    observed = float(differences.mean())
    rng = np.random.default_rng(42)
    blocks = {}
    for size in (4, 28):
        means = []
        for _ in range(DRAWS//100):
            starts = rng.integers(n, size=(100, math.ceil(n/size), 1))
            indices = (starts+np.arange(size)).reshape(100, -1)[:, :n] % n
            means.extend(differences[indices].mean(axis=1))
        centered = np.asarray(means)-observed
        blocks[str(size)] = dict(interval=np.quantile(means, [0.025, 0.975]).tolist(),
                                 p=(1+int((centered>=observed).sum()))/(DRAWS+1))
    ranked = differences[np.argsort(np.abs(differences), kind="stable")]
    return dict(reduction=observed, blocks=blocks, p=max(b["p"] for b in blocks.values()),
                drop_one=float(ranked[:-1].mean()), drop_5pct=float(ranked[:-math.ceil(n/20)].mean()))


def compare(series):
    results = {}
    for pair in PAIRS:
        for metric in METRICS:
            values = [r["fixed"][metric]-r["scaled"][metric] for r in series[pair]["rows"]]
            results[pair+" "+metric] = contrast(np.asarray(values))
    adjusted = holm([v["p"] for v in results.values()])
    for item, p in zip(results.values(), adjusted, strict=True):
        item["holm"] = p
    return results


def run(history, original):
    with catalog(history.storage) as db:
        for pair in PAIRS:
            preflight(db, specification(pair), "S1")
    rows = [read(history, pair, 0, 260, MODEL_START) for pair in PAIRS]
    if digest(rows)!=original["source"]:
        raise ValueError("Changed P1 dataset")
    inputs = {p:reconstruct(np.array([r[4] for r in data]), SPLIT, original["variance"][p])
              for p, data in zip(PAIRS, rows, strict=True)}
    if any(len(args[2])!=319 for args in inputs.values()):
        raise ValueError("Changed P1 schedule")
    series = {p:evaluate(*args) for p, args in inputs.items()}
    return dict(source=original["source"], parent=digest(original), series=series,
                comparisons=compare(series), approved=False)


def index(store, result):
    checksum = digest(result)
    with catalog(store) as db:
        for pair in PAIRS:
            record(db, specification(pair), "S1", result["source"],
                   dict(receipt=checksum, averages=result["series"][pair]["averages"]))
