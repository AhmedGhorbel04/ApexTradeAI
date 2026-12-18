"""Retrospective selection diagnostics for the complete fixed discovery-v1 family."""
import itertools
import json
import math
from statistics import NormalDist

import numpy as np

from .archive import MODEL_START,digest,read
from .discovery import BUDGET,hypotheses,rule
from .features import features
from .history import History
from .market import PAIRS
from .replay import simulate
from .storage import Storage,configure,publish
from .study import metrics


def sharpes(panel):
    if panel.ndim!=2 or min(panel.shape)<2 or not np.isfinite(panel).all():
        raise ValueError("Incomplete trial panel")
    scale = panel.std(axis=0,ddof=1)
    if np.any((scale<1e-14)&(np.abs(panel.mean(axis=0))>1e-14)):
        raise ValueError("Nonzero constant series")
    return np.divide(panel.mean(axis=0),scale,out=np.zeros_like(scale),where=scale>1e-14)


def deflated(panel):
    ratios = sharpes(panel)
    n,k = panel.shape
    best = int(np.argmax(ratios))
    series = panel[:,best]
    sd = float(series.std())
    if sd<1e-14 or ratios.std()<1e-14:
        return dict(status="degenerate")
    z = (series-series.mean())/sd
    skew,kurtosis = float(np.mean(z**3)),float(np.mean(z**4))
    phi = NormalDist()
    gamma = 0.5772156649015329
    extreme = (1-gamma)*phi.inv_cdf(1-1/k)+gamma*phi.inv_cdf(1-1/(k*math.e))
    benchmark = float(ratios.std(ddof=1))*extreme
    sr = float(ratios[best])
    variance = (1-skew*sr+(kurtosis-1)*sr*sr/4)/(n-1)
    if variance<=0 or not math.isfinite(variance):
        raise ValueError("Invalid Sharpe uncertainty")
    return dict(status="diagnostic",winner=best,observations=n,trials=k,sharpe=sr,
                benchmark=benchmark,skew=skew,kurtosis=kurtosis,
                dsr=phi.cdf((sr-benchmark)/math.sqrt(variance)))


def symmetric(panel,blocks):
    if blocks not in (8,12) or len(panel)%blocks or len(panel)<blocks*5:
        raise ValueError("Need equal contiguous blocks")
    sharpes(panel)
    index = np.arange(len(panel)).reshape(blocks,-1)
    universe = set(range(blocks))
    failures = []
    ties = 0
    for chosen in itertools.combinations(range(blocks),blocks//2):
        other = sorted(universe.difference(chosen))
        train = sharpes(panel[index[list(chosen)].ravel()])
        test = sharpes(panel[index[other].ravel()])
        winners = np.flatnonzero(train==train.max())
        ties += int(len(winners)>1)
        # Midrank ties. Average over tied training winners to avoid column order bias.
        below = 0
        for winner in winners:
            rank = np.sum(test<test[winner])+(1+np.sum(test==test[winner]))/2
            below += int(rank/(len(test)+1)<=0.5)
        failures.append(below/len(winners))
    return dict(blocks=blocks,splits=len(failures),tied_winners=ties,pbo=float(np.mean(failures)))


def reconstruct(history):
    root = history.storage.root
    trial = json.loads((root/"reports/discovery-v1/summary.json").read_text())
    data = [read(history,p,0,180,MODEL_START) for p in PAIRS]
    fingerprint = digest(data)
    ids = {item["id"]:item for item in trial["results"]}
    if fingerprint!=trial["summary"]["dataset"] or len(ids)!=BUDGET or len(trial["results"])!=BUDGET:
        raise ValueError("Discovery cohort mismatch")
    columns,order = [],[]
    for i,pair in enumerate(PAIRS):
        rows = data[i]
        first,end = 121*24,len(rows)
        observations = [(j,features(rows,data[1-i],j)) for j in range(first-2,end-2)]
        for params in hypotheses():
            key = digest([fingerprint,pair,params,"v1"])
            saved = ids[key]["validation"]
            targets = {j:rule(params,obs) for j,obs in observations}
            sim = simulate(pair,rows,"research",first,end,targets=targets)
            stats,changes = metrics(sim,rows,first,end,1)
            if any(stats[k]!=saved[k] for k in ("net","drawdown","fills")):
                raise ValueError("Unreconciled return series")
            columns.append(changes)
            order.append(key)
    if set(order)!=set(ids):
        raise ValueError("Survivor filtering")
    return np.array(columns).T,order


def run(history):
    history.storage.admit()
    panel,ids = reconstruct(history)
    report = dict(order=ids,returns=digest(panel.tolist()),hourly=deflated(panel),
                  symmetric=[symmetric(panel,n) for n in (8,12)],deployment=False)
    path = history.storage.root/"reports/selection-v1.json"
    if path.exists():
        if digest(json.loads(path.read_text()))!=digest(report):
            raise ValueError("Changed selection diagnostics")
    else:
        publish(path,json.dumps(report,allow_nan=False).encode())
    return {k:v for k,v in report.items() if k!="order"}


if __name__=="__main__":
    configure()
    store = Storage()
    with store.lock("allocation"):
        history = History(store)
        try:
            print(json.dumps(run(history)))
        finally:
            history.db.close()
