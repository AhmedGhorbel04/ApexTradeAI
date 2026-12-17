"""Offline six-hour interval diagnostics on disjoint calibration and scoring blocks."""
import json
import math

from .archive import MODEL_START, read
from .features import features
from .market import PAIRS
from .statistics import block_risk
from .storage import publish


def radius(errors, coverage=0.9):
    if (len(errors)<40 or not 0 < coverage < 1 or
            not all(math.isfinite(x) and x>=0 for x in errors)):
        raise ValueError("Invalid calibration")
    rank = math.ceil((len(errors)+1)*coverage)
    if rank > len(errors):
        raise ValueError("Insufficient uncertainty history")
    return sorted(errors)[rank-1]


def coverage_report(rows,peer):
    import numpy as np
    from .models import fit, predict, labels, matrix
    cutoff, boundary = 90*24, 120*24
    x, _ = matrix(rows,peer,48,cutoff-6)
    model = fit(x,labels(rows,48,cutoff))

    def residuals(first,end):
        values, _ = matrix(rows,peer,first,end-6)
        truth = labels(rows,first,end)[::6,1]
        estimates = predict(model,values[::6])["logistic"][:,1]
        return np.abs(truth-estimates).tolist()

    calibration = residuals(cutoff+24,boundary)
    width = radius(calibration)
    first = boundary+24
    errors = residuals(first,len(rows))
    groups = {}
    for i,error in enumerate(errors):
        _,regime,vol = features(rows,peer,first+6*i)
        for k in ("overall","regime-"+regime,"vol-"+vol):
            groups.setdefault(k,[]).append(error)
    observed = {k:dict(n=len(v), coverage=sum(e<=width for e in v)/len(v),
                       mean_error=sum(v)/len(v)) for k,v in groups.items()}
    return dict(radius=width,calibration_n=len(calibration),scores=observed,
                anomalies=sum(e>width for e in errors))


def assess(history):
    history.storage.admit()
    rows = [read(history,p,0,180,MODEL_START) for p in PAIRS]
    report = {}
    for i,p in enumerate(PAIRS):
        result = coverage_report(rows[i], rows[1-i])
        daily = [b[4]/a[4]-1 for a,b in zip(rows[i][23::24],rows[i][47::24])]
        result["asset_risk"] = [block_risk(daily,block=b) for b in (3,7,14)]
        report[p] = result
    path = history.storage.root / "reports/intervals.json"
    path.parent.mkdir(exist_ok=True)
    publish(path,json.dumps(report,allow_nan=False).encode())
    return {p:{k:r["scores"].get(k) for k in ("overall","vol-high")} for p,r in report.items()}
