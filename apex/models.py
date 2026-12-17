"""CPU-only prediction experiments using closed hourly observations."""
import json

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .archive import MODEL_START, digest, read
from .features import NAMES, features
from .market import PAIRS, symbol
from .storage import publish

HORIZON = 6
VERSION = "B1"
BASE = ("prevalence", "logistic", "forest")


def matrix(rows, peer, begin, end):
    observations = [features(rows, peer, i) for i in range(begin, end)]
    return np.array([f[0] for f in observations]), np.array([f[1] for f in observations])


def labels(rows, begin, end):
    """end is the exclusive observation boundary, including the final label endpoint."""
    targets = []
    for i in range(begin, end-HORIZON):
        path = [rows[j][4]/rows[j-1][4]-1 for j in range(i+1, i+HORIZON+1)]
        forward = rows[i+HORIZON][4]/rows[i][4]-1
        targets.append((float(forward > 0), forward, min(0, forward),
                        sum(x*x for x in path)**0.5))
    return np.asarray(targets)


def fit(x, y):
    if len(x) != len(y) or len(x) < 500 or len(np.unique(y[:,0])) < 2:
        raise ValueError("Insufficient training history")
    opts = dict(n_estimators=24, max_depth=5, min_samples_leaf=40, random_state=42, n_jobs=1)
    return dict(prevalence=y.mean(axis=0),
                logistic=make_pipeline(StandardScaler(), LogisticRegression(max_iter=300)).fit(x, y[:,0]),
                ridge=make_pipeline(StandardScaler(), Ridge(alpha=100)).fit(x, y[:,1:]),
                forest=RandomForestClassifier(**opts).fit(x, y[:,0]),
                trees=RandomForestRegressor(**opts).fit(x, y[:,1:]))


def predict(models, x):
    out = {"prevalence":np.tile(models["prevalence"], (len(x),1))}
    for name, reg in (("logistic","ridge"), ("forest","trees")):
        p = models[name].predict_proba(x)[:,1]
        estimates = models[reg].predict(x)
        estimates[:,1] = np.minimum(estimates[:,1], 0)
        estimates[:,2] = np.maximum(estimates[:,2], 0)
        out[name] = np.column_stack((p, estimates))
    return out


def score(predictions, truth):
    if predictions.shape != truth.shape or not np.isfinite(predictions).all():
        raise ValueError("Invalid predictions")
    p = predictions[:,0]
    bins = []
    for k in range(10):
        take = np.minimum((p*10).astype(int),9) == k
        if take.any():
            bins.append(dict(count=int(take.sum()), predicted=float(p[take].mean()),
                             observed=float(truth[take,0].mean())))
    errors = np.abs(predictions-truth)
    return dict(count=len(truth), brier=float(np.mean(errors[:,0]**2)),
                return_mae=float(errors[:,1].mean()), downside_mae=float(errors[:,2].mean()),
                volatility_mae=float(errors[:,3].mean()), calibration=bins,
                ece=sum(b["count"]*abs(b["predicted"]-b["observed"]) for b in bins)/len(p))


def prepare(series, boundary):
    rows, peer = series
    if boundary+24+HORIZON >= len(rows) or len(rows) != len(peer):
        raise ValueError("Invalid prediction window")
    train, train_regime = matrix(rows, peer, 48, boundary-HORIZON)
    target = labels(rows, 48, boundary)
    first = boundary+24
    x, zones = matrix(rows, peer, first, len(rows)-HORIZON)
    models = fit(train, target)
    forecasts = predict(models, x)
    importance = dict(zip(NAMES, models["forest"].feature_importances_.tolist()))
    return forecasts, importance, zones, (train, target, train_regime)


def validate(history):
    storage = history.storage
    folder = storage.root / "reports"
    folder.mkdir(exist_ok=True)
    summary = {}
    for day in (180,240):
        storage.admit()
        data = [read(history, p, 0, day+60, MODEL_START) for p in PAIRS]
        for index,pair in enumerate(PAIRS):
            key = f"{VERSION}-{symbol(pair)}-{day}"
            path = folder / (key+".json")
            series = data[index], data[1-index]
            fingerprint = digest([series, VERSION, sklearn.__version__])
            if path.exists():
                result = json.loads(path.read_text())
                if result["input"] != fingerprint:
                    raise ValueError("Experiment identity changed")
            else:
                predictions, importance, _, _ = prepare(series, day*24)
                truth = labels(series[0], day*24+24, len(series[0]))
                result = dict(input=fingerprint, importance=importance, version=sklearn.__version__,
                              scores={k:score(v, truth) for k,v in predictions.items()})
                publish(path, json.dumps(result, allow_nan=False).encode())
            summary[key] = {k:round(v["brier"],6) for k,v in result["scores"].items()}
    return summary
