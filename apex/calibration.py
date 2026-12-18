"""Protocol G. Delayed updates on non-overlapping development outcomes only."""
import json
import math
from collections import deque
from statistics import mean

import numpy as np
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .archive import MODEL_START, digest, read
from .history import History
from .lab import DAYS, matrix, spans, tensors
from .market import PAIRS
from .storage import Storage, configure, publish
from .study import block_test
from .uncertainty import radius
from .validation import holm


def delayed(calibration,probability,errors,truth):
    """At index i the newest admissible label is i-2, including for intercept updates."""
    n = len(probability)
    if len(truth)!=n or len(errors)!=n or not n:
        raise ValueError("Unaligned observations")
    window = deque(calibration,maxlen=len(calibration))
    offset = 0.0
    issued = []
    for i,p in enumerate(probability):
        if not 0<=p<=1:
            raise ValueError("Bad probability")
        if i>=2:
            j = i-2
            if truth[j] not in (0,1):
                raise ValueError("Invalid direction")
            window.append(abs(errors[j]))
            offset = min(1,max(-1,offset+0.1*(truth[j]-issued[j][0])))
        adjusted = p/(p+(1-p)*math.exp(-offset))
        issued.append((adjusted,radius(window)))
    return np.asarray(issued)


def score(errors,width):
    outside = np.maximum(0,np.abs(errors)-width)
    losses = 2*width+20*outside
    return losses,dict(coverage=float(np.mean(outside==0)),width=float(2*np.mean(width)),
                       lower=int(sum(errors < -width)),upper=int(sum(errors > width)),
                       score=float(np.mean(losses)))


def challenge(reference,alternative):
    gain = (reference-alternative).tolist()
    return dict(gain=mean(gain),p=max(block_test(gain,b) for b in (4,12)))


def compare(rows,table,day,baseline):
    fit,cal,window = spans(day)
    tx,_,ty = tensors(rows,table,fit)
    cx,_,cy = tensors(rows,table,cal)
    x,_,y = tensors(rows,table,window)
    logit = make_pipeline(StandardScaler(),LogisticRegression(alpha=10,max_iter=300))
    reg = make_pipeline(StandardScaler(),Ridge(alpha=100))
    p = logit.fit(tx,ty[:,0]).predict_proba(x)[:,1]
    if not math.isclose(float(np.mean((p-y[:,0])**2)),baseline["brier"],abs_tol=1e-12):
        raise ValueError("Different logistic reference")
    reg.fit(tx,ty[:,1])
    initial = np.abs(cy[::6,1]-reg.predict(cx[::6])).tolist()
    errors = y[::6,1]-reg.predict(x[::6])
    truth,p = y[::6,0],p[::6]
    online,widths = delayed(initial,p,errors,truth).T
    fixed_loss,fixed = score(errors,radius(initial))
    target = baseline["intervals"]["fixed"]
    if fixed["coverage"]!=target["coverage"] or not math.isclose(fixed["width"],target["mean_width"]):
        raise ValueError("Different interval reference")
    rolling_loss,rolling = score(errors,widths)
    original,adapted = (p-truth)**2,(online-truth)**2
    return dict(n=len(p),fixed=fixed,rolling=rolling,brier=float(original.mean()),
                adjusted_brier=float(adapted.mean()),bands=challenge(fixed_loss,rolling_loss),
                probability=challenge(original,adapted))


def summary(folds):
    if {(r["day"],r["pair"]) for r in folds}!={(d,p) for d in DAYS for p in PAIRS} or len(folds)!=6:
        raise ValueError("Incomplete calibration experiment")
    tests = [r[k] for r in folds for k in ("bands","probability")]
    for item,value in zip(tests,holm([v["p"] for v in tests]),strict=True):
        item["adjusted"] = value
    out = dict(n=sum(r["n"] for r in folds),approved=False,
               significant=sum(v["adjusted"]<=0.05 and v["gain"]>0 for v in tests))
    for k in ("fixed","rolling"):
        out[k] = {key:mean(r[k][key] for r in folds) for key in ("coverage","width","score")}
        out[k].update({key:sum(r[k][key] for r in folds) for key in ("lower","upper")})
    for k in ("brier","adjusted_brier"):
        out[k] = mean(r[k] for r in folds)
    return out


def run(history):
    store = history.storage
    store.admit()
    directory = store.root/"reports"
    folder = directory/"G1"
    folder.mkdir(exist_ok=True,parents=True)
    data = [read(history,p,0,260,MODEL_START) for p in PAIRS]
    source = digest(data)
    old = json.loads((directory/"E1/report.json").read_text())
    seal = json.loads((directory/"E1/receipt.json").read_text())["digest"]
    if digest(old)!=seal or old["summary"]["input"]!=source:
        raise ValueError("Changed E1 evidence")
    records = {(r["pair"],r["day"]):r["models"]["full"] for r in old["folds"]}
    folds = []
    for i,pair in enumerate(PAIRS):
        table = None
        for day in DAYS:
            store.admit()
            path = folder/f"{i}-{day}.json"
            meta = dict(pair=pair,day=day,source=source,reference=seal,version="G1")
            if not path.exists():
                if table is None:
                    table = matrix(data[i],data[1-i])
                row = dict(**meta,**compare(data[i],table,day,records[pair,day]))
                publish(path,json.dumps(dict(row=row,sha=digest(row)),allow_nan=False).encode())
            saved = json.loads(path.read_text())
            row = saved["row"]
            if digest(row)!=saved["sha"] or any(row[k]!=v for k,v in meta.items()):
                raise ValueError("Changed calibration fold")
            folds.append(row)
    report = dict(result=summary(folds),folds=folds)
    path = folder/"report.json"
    if path.exists():
        if digest(json.loads(path.read_text()))!=digest(report):
            raise ValueError("Calibration report conflict")
    else:
        publish(path,json.dumps(report,allow_nan=False).encode())
    return report["result"]


if __name__=="__main__":
    configure()
    store = Storage()
    with store.lock("allocation"):
        h = History(store)
        try:
            print(json.dumps(run(h),allow_nan=False))
        finally:
            h.db.close()
