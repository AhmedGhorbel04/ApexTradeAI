"""Protocol E. Development-only expanding folds. No registry or execution imports."""
import json
import math
import statistics

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .allocation import weights
from .archive import MODEL_START, digest, read
from .features import features
from .history import History
from .market import PAIRS
from .models import labels
from .replay import STRATEGIES, simulate
from .statistics import block_risk
from .storage import Storage, configure, publish
from .study import block_test, metrics
from .uncertainty import radius
from .validation import holm

DAYS = (110,160,210)
MODELS = ("compact","full","extra","blend")
RULES = ("dislocation","compression","pullback")
VERSION = "E1"


def spans(day):
    if day not in DAYS:
        raise ValueError("Unregistered boundary")
    t = day*24
    # All ends exclusive. Forecast labels use six future closes.
    return ((48,t-720), (t-720+24,t), (t+24,t+1200))


def matrix(rows,peer):
    obs = [features(rows,peer,i) for i in range(48,len(rows))]
    return (np.asarray([o[0] for o in obs]),np.asarray([o[1] for o in obs]))


def tensors(rows,table,window):
    start,stop = window
    x,zones = table
    span = slice(start-48,stop-54)
    y = labels(rows,start,stop)
    if len(x[span])!=len(y) or not np.isfinite(y).all():
        raise ValueError("Unaligned samples")
    return x[span],zones[span],y[:,:2]


def candidates(x,y,values):
    if not np.isfinite(x).all() or not np.isfinite(values).all():
        raise ValueError("Bad model inputs")
    result = {}
    for name,cols in (("compact",[0,1,2,6,8,13]),("full",slice(None)),("extra",slice(None))):
        if name=="extra":
            opts = dict(n_estimators=32,max_depth=5,min_samples_leaf=40,n_jobs=1,random_state=42)
            classifier,regressor = ExtraTreesClassifier(**opts),ExtraTreesRegressor(**opts)
        else:
            classifier = make_pipeline(StandardScaler(),LogisticRegression(alpha=10,max_iter=300))
            regressor = make_pipeline(StandardScaler(),Ridge(alpha=100))
        a,b = x[:,cols],values[:,cols]
        prob = classifier.fit(a,y[:,0]).predict_proba(b)[:,1]
        move = regressor.fit(a,y[:,1]).predict(b)
        result[name] = np.column_stack((prob,move))
    result["blend"] = np.mean(list(result.values()),axis=0)
    return result


def intervals(cx,cy,cp,x,y,point):
    # Non-overlapping labels. Scaling uses already observed 24-hour volatility only.
    residual = np.abs(cy[::6,1]-cp[::6,1])
    err = np.abs(y[::6,1]-point[::6,1])
    prior = np.maximum(cx[::6,6],1e-5)
    scale = np.maximum(x[::6,6],1e-5)
    def assess(width):
        return dict(coverage=float(np.mean(err<=width)),mean_width=float(2*np.mean(width)),
                    misses=int(np.sum(err>width)))
    return dict(n=len(err),fixed=assess(radius(residual.tolist())),
                scaled=assess(scale*radius((residual/prior).tolist())))


def spreads(rows,peer,fit,indices):
    # Only the training prices determine the log hedge ratio and equilibrium.
    a,b = fit
    lx,ly = [np.log([r[4] for r in v]) for v in (peer,rows)]
    beta,intercept = statistics.linear_regression(lx[a:b].tolist(),ly[a:b].tolist())
    residual = ly-beta*lx-intercept
    sigma = np.std(residual[a:b],ddof=1)
    if not math.isfinite(sigma) or sigma<=1e-10:
        raise ValueError("Degenerate residual")
    z = residual/sigma
    events = [i for i in indices[::6] if abs(z[i])>=2]
    hits = sum(bool(abs(z[i+6])<abs(z[i])) for i in events)
    return z[indices],dict(beta=beta,events=len(events),converged=hits,
                           convergence=hits/len(events) if events else None)


def plans(x,zones,z,pred):
    safe = ~np.isin(zones,["abnormal","thin","uncertain"])
    rules = {"dislocation":(z<-2)&(x[:,0]>0)&(x[:,13]<0),
             "compression":(x[:,7]<0.8)&(x[:,11]>0)&(x[:,8]>1),
             "pullback":(x[:,2]>0)&(x[:,1]<0)&(x[:,0]>0)&(x[:,3]>0)}
    for name,p in pred.items():
        rules[name] = (p[:,0]>=0.65)&(p[:,1]>0.0034)
    return {k:safe&v for k,v in rules.items()}


def backtest(pair,rows,window,name,targets):
    a,b = window
    report = {}
    for label,cost in (("base",1),("stress",2)):
        sim = simulate(pair,rows,name,a,b,cost,targets=targets)
        stats,changes = metrics(sim,rows,a,b,cost)
        stats["unresolved"] = bool(sim["open_units"])
        report[label] = stats
        if cost==1 and targets is not None:
            report["p"] = max(block_test(changes,k) for k in (24,72))
    return report


def fold(pair,rows,peer,table,day):
    fit,cal,window = spans(day)
    tx,_,ty = tensors(rows,table,fit)
    cx,_,cy = tensors(rows,table,cal)
    x,zones,y = tensors(rows,table,window)
    both = candidates(tx,ty,np.vstack([cx,x]))
    pred = {k:v[len(cx):] for k,v in both.items()}
    indices = list(range(window[0],window[1]-6))
    z,rv = spreads(rows,peer,fit,indices)
    signals = plans(x,zones,z,pred)
    models = {}
    baseline = float(np.mean((y[:,0]-ty[:,0].mean())**2))
    for name,p in pred.items():
        loss = (y[:,0]-p[:,0])**2
        models[name] = dict(brier=float(np.mean(loss)),gain=baseline-float(np.mean(loss)),
                            errors_by_regime={str(k):dict(n=int(sum(zones==k)),brier=float(loss[zones==k].mean()))
                                              for k in set(zones)},
                            intervals=intervals(cx,cy,both[name][:len(cx)],x,y,p))
    runs = {k:backtest(pair,rows,window,k,None) for k in STRATEGIES}
    for k,v in signals.items():
        targets = dict(zip(indices,map(bool,v),strict=True))
        runs[k] = dict(alerts=int(sum(v)),**backtest(pair,rows,window,k,targets))
    return dict(pair=pair,day=day,models=models,prevalence_brier=baseline,
                relative=rv,runs=runs,fit=fit,calibration=cal,window=window)


def portfolio(data,pair_folds,day):
    a,_ = spans(day)[2]
    caps = weights(data,a)
    # Historical asset shocks on a fixed 4.9% total budget. No implied fills.
    closes = [[r[4] for r in rows[23:a-24:24]] for rows in data]
    paired = [[v/u-1 for u,v in zip(c,c[1:])] for c in closes]
    result = {}
    for rule,w in caps.items():
        if min(w)<0 or sum(w)>1 or max(w)>0.8:
            raise ValueError("Invalid portfolio")
        # Scale down isolated prefunded, risk-capped sleeve paths. No cross-funding.
        legs = [f["runs"]["blend"] for f in pair_folds]
        result[rule] = dict(weights=w,**{
            mode:math.fsum(v*leg[mode]["net"] for v,leg in zip(w,legs,strict=True))
            for mode in ("base","stress")})
        result[rule]["open_legs"] = sum(r[m]["unresolved"] for r in legs for m in ("base","stress"))
        moves = [0.049*(w[0]*x+w[1]*y) for x,y in zip(*paired,strict=True)]
        result[rule]["risk"] = block_risk(moves)
        result[rule]["joint_crash"] = -0.049*(0.4*w[0]+0.6*w[1])
    return result


def summarize(records):
    expected = {(p,d) for p in PAIRS for d in DAYS}
    if {(r["pair"],r["day"]) for r in records}!=expected:
        raise ValueError("Missing or duplicated fold")
    trials = [f["runs"][k] for f in records for k in MODELS+RULES]
    if len(trials)!=42:
        raise ValueError("Incomplete family")
    for row,p in zip(trials,holm([v["p"] for v in trials]),strict=True):
        row["adjusted"] = p
    board = {}
    for k in STRATEGIES+MODELS+RULES:
        scores = [f["runs"][k] for f in records]
        out = dict(mean_net=statistics.mean(v["base"]["net"] for v in scores),
                   mean_stress=statistics.mean(v["stress"]["net"] for v in scores),
                   positive=sum(v["base"]["net"]>0 for v in scores),
                   fills=sum(v["base"]["fills"] for v in scores),
                   open_legs=sum(v[m]["unresolved"] for v in scores for m in ("base","stress")))
        if k in MODELS:
            out["brier_gain"] = statistics.mean(f["models"][k]["gain"] for f in records)
        if k in MODELS+RULES:
            out["passes"] = sum(v["adjusted"]<=0.05 and v["stress"]["net"]>0
                                and not v["base"]["unresolved"] and not v["stress"]["unresolved"]
                                and v["base"]["drawdown"]<=0.05
                                and v["base"]["net"]>max(f["runs"][c]["base"]["net"] for c in STRATEGIES)
                                and (k not in MODELS or f["models"][k]["gain"]>0)
                                for f,v in zip(records,scores,strict=True))
        board[k] = out
    return board


def prior_failures(root):
    # Read frozen summary metrics only. Never refit or tune on final data.
    path = root/"reports"
    results = {}
    for name in ("A","B"):
        filename = f"study-{name}.json"
        raw = json.loads((path/filename).read_text())
        if digest(raw)!=json.loads((root/"data"/filename).read_text())["report"]:
            raise ValueError("Changed prior evidence")
        if name=="A":
            runs = [r for r in raw["folds"] if r["final"] and r["strategy"]!="cash" and r["stress"]==1]
            results[name] = dict(n=len(runs),negative=sum(r["net"]<0 for r in runs),
                negative_after_fee_addback=sum(r["net"]+r["fees"]/10000<0 for r in runs),
                fees=sum(r["fees"] for r in runs),fills=sum(r["fills"] for r in runs))
        else:
            pairs = [(r,f["baseline"]) for f in raw[-2:] for r in f["candidates"].values()]
            results[name] = dict(n=len(pairs),worse_brier=sum(r["brier"]>=b["brier"] for r,b in pairs),
                negative_stress=sum(r["stress"]["net"]<0 for r,_ in pairs))
    rows = json.loads((path/"discovery-v1/summary.json").read_text())["results"]
    results["discovery"] = dict(n=len(rows),positive=sum(r["validation"]["net"]>0 for r in rows),
        positive_stress=sum(r["stress"]["net"]>0 for r in rows),significant=sum(r["adjusted"]<=0.05 for r in rows))
    return results


def verify(report,source):
    summary,records = report["summary"],report["folds"]
    if (summary["version"]!=VERSION or summary["input"]!=source
            or summary["champion"]!="cash" or summary["approved"]!=[]):
        raise ValueError("Unexpected study metadata")
    for f in records:
        if (tuple(tuple(f[k]) for k in ("fit","calibration","window"))!=spans(f["day"])
                or set(f["runs"])!=set(STRATEGIES+MODELS+RULES)):
            raise ValueError("Changed research protocol")
    before = digest(records)
    if summarize(records)!=summary["board"] or digest(records)!=before:
        raise ValueError("Changed competition")
    return summary


def run(history):
    storage = history.storage
    storage.admit()
    folder = storage.root/"reports"/VERSION
    folder.mkdir(exist_ok=True,parents=True)
    data = [read(history,p,0,260,MODEL_START) for p in PAIRS]
    source = digest(data)
    path = folder/"report.json"
    receipt = folder/"receipt.json"
    if receipt.exists():
        report = json.loads(path.read_text())
        if digest(report)!=json.loads(receipt.read_text())["digest"]:
            raise ValueError("Changed development report")
        return verify(report,source)
    records = []
    portfolios = {}
    for i,p in enumerate(PAIRS):
        rows,peer = data[i],data[1-i]
        table = None
        for day in DAYS:
            storage.admit()
            file = folder/f"{i}-{day}.json"
            if file.exists():
                saved = json.loads(file.read_text())
                record = saved["record"]
                if (saved["input"]!=source or digest(record)!=saved["hash"]
                        or record["pair"]!=p or record["day"]!=day):
                    raise ValueError("Changed experiment")
            else:
                if table is None:
                    table = matrix(rows,peer)
                record = fold(p,rows,peer,table,day)
                publish(file,json.dumps(dict(record=record,input=source,hash=digest(record)),allow_nan=False).encode())
            records.append(record)
    for day in DAYS:
        portfolios[str(day)] = portfolio(data,[r for r in records if r["day"]==day],day)
    summary = dict(version=VERSION,input=source,champion="cash",approved=[],board=summarize(records),
                   allocation=portfolios,prior=prior_failures(storage.root))
    # Canonicalize integer horizon keys to their on-disk JSON string form before hashing.
    report = json.loads(json.dumps(dict(summary=summary,folds=records),allow_nan=False))
    verify(report,source)
    if path.exists() and digest(json.loads(path.read_text()))!=digest(report):
        raise ValueError("Inconsistent recovery")
    publish(path,json.dumps(report,allow_nan=False).encode())
    publish(receipt,json.dumps(dict(digest=digest(report))).encode())
    return report["summary"]


def main():
    configure()
    storage = Storage()
    with storage.lock("allocation"):
        h = History(storage)
        try:
            print(json.dumps(run(h)))
        finally:
            h.db.close()


if __name__=="__main__":
    main()
