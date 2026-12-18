"""Protocol I1. Fixed CPU benchmarks, fold receipts and time-ordered model scores."""
import json
import statistics
import time

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from .archive import MODEL_START, digest, read
from .catalog import candidate, catalog, preflight, record
from .forecast import read as receipt, save
from .history import History
from .lab import DAYS, backtest, intervals, matrix, spans, tensors
from .market import PAIRS
from .recurrent import predict
from .storage import Storage, configure
from .validation import holm

NAMES = ("hist", "gru", "lstm")


def model_spec(pair,day,name):
    params = dict(model=name,horizon=6,threshold=0.65,hurdle=0.0034)
    if name=="hist":
        params.update(rounds=40,leaves=7,bins=64,rate=0.06)
    else:
        params.update(units=8,steps=8,epochs=8,rate=0.003)
    return candidate(pair,day,params)


def estimate(name, tx, ty, values):
    if name == "hist":
        options = dict(max_iter=40, max_leaf_nodes=7, min_samples_leaf=40, max_bins=64,
                       learning_rate=0.06, early_stopping=False, random_state=42)
        pc = HistGradientBoostingClassifier(**options).fit(tx, ty[:, 0])
        reg = HistGradientBoostingRegressor(**options).fit(tx, ty[:, 1])
        out = np.column_stack((pc.predict_proba(values)[:, 1], reg.predict(values)))
    else:
        out = predict(name, tx, ty, values)
    if (out.shape!=(len(values), 2) or not np.isfinite(out).all()
            or np.any((out[:, 0]<0)|(out[:, 0]>1))):
        raise ValueError("Invalid forecast")
    return out


def inputs(store, history):
    data = [read(history, pair, 0, 260, MODEL_START) for pair in PAIRS]
    src = store.root/"reports/E1"
    report = json.loads((src/"report.json").read_text())
    seal = json.loads((src/"receipt.json").read_text())["digest"]
    if digest(report)!=seal or digest(data)!=report["summary"]["input"]:
        raise ValueError("Changed baseline")
    old = {(v["pair"], v["day"]):v for v in report["folds"]}
    if len(old)!=6:
        raise ValueError("Incomplete reference")
    return data, old, seal


def benchmark(pair, day, table, rows, original):
    fit, cal, window = spans(day)
    tx, _, ty = tensors(rows, table, fit)
    cx, _, cy = tensors(rows, table, cal)
    x, zones, y = tensors(rows, table, window)
    controls = {k:original["runs"][k]["base"]["net"] for k in ("cash","hold","sma","momentum")}
    result = {}
    for name in NAMES:
        start = time.perf_counter()
        # Keep actual intervening features as context. Neither embargo supplies labels.
        out = estimate(name, tx, ty, table[0][:window[1]-48-6])
        elapsed = time.perf_counter()-start
        cp = out[cal[0]-48:cal[1]-54]
        point = out[window[0]-48:]
        loss = (point[:, 0]-y[:, 0])**2
        safe = ~np.isin(zones, ["abnormal","thin","uncertain"])
        signals = safe & (point[:, 0]>=0.65) & (point[:, 1]>0.0034)
        targets = {window[0]+i:bool(v) for i,v in enumerate(signals)}
        replay = backtest(pair, rows, window, name, targets)
        result[name] = dict(seconds=elapsed, forecasts=digest(point.tolist()),
            brier=float(loss.mean()), mae=float(np.mean(abs(point[:, 1]-y[:, 1]))),
            by_regime={str(z):dict(n=int(sum(zones==z)),brier=float(loss[zones==z].mean()))
                       for z in sorted(set(zones))},
            uncertainty=intervals(cx, cy, cp, x, y, point), signals=int(signals.sum()),
            control_excess={k:replay["base"]["net"]-v for k,v in controls.items()}, **replay)
    return dict(reference=original["models"]["full"]["brier"],
                prevalence=original["prevalence_brier"], models=result)


def leaderboard(folds):
    if len(folds)!=6 or {(r["pair"],r["day"]) for r in folds}!={(p,d) for p in PAIRS for d in DAYS}:
        raise ValueError("Incomplete competition")
    trials = [r["models"][k] for r in folds for k in NAMES]
    for item,p in zip(trials,holm([v["p"] for v in trials]),strict=True):
        item["adjusted"] = p
    board = {}
    for k in NAMES:
        group = [r["models"][k] for r in folds]
        board[k] = dict(brier=statistics.mean(r["brier"] for r in group),
            mae=statistics.mean(r["mae"] for r in group),
            seconds=sum(r["seconds"] for r in group),
            net=statistics.mean(r["base"]["net"] for r in group),
            stress=statistics.mean(r["stress"]["net"] for r in group),
            positive=sum(r["base"]["net"]>0 for r in group),
            significant=sum(r["adjusted"]<=0.05 and r["base"]["net"]>0 for r in group),
            coverage=statistics.mean(r["uncertainty"]["fixed"]["coverage"] for r in group))
    return dict(champion="cash",approved=[],models=board,
                logistic=statistics.mean(r["reference"] for r in folds),
                prevalence=statistics.mean(r["prevalence"] for r in folds))


def run(history):
    store = history.storage
    store.admit()
    data, old, seal = inputs(store, history)
    folder = store.root/"reports/I1"
    folder.mkdir(exist_ok=True)
    path = folder/"report.json"
    folds = []
    with threadpool_limits(limits=1):
        for i, pair in enumerate(PAIRS):
            table = None
            for day in DAYS:
                file = folder/f"{i}-{day}.json"
                meta = dict(pair=pair,day=day,source=seal,version="I1")
                if not file.exists():
                    if path.exists():
                        raise ValueError("Missing sealed fold")
                    with catalog(store) as db:
                        for name in NAMES:
                            preflight(db,model_spec(pair,day,name),"I1")
                    store.admit()
                    if table is None:
                        table = matrix(data[i],data[1-i])
                    save(file,dict(**meta,**benchmark(pair,day,table,data[i],old[pair,day])))
                row = receipt(file)
                if any(row[k]!=v for k,v in meta.items()):
                    raise ValueError("Different experiment")
                folds.append(row)
    report = dict(result=leaderboard(folds),folds=folds)
    if not path.exists():
        save(path,report)
    if digest(report)!=digest(receipt(path)):
        raise ValueError("Changed competition")
    with catalog(store) as db:
        for row in folds:
            for name,trial in row["models"].items():
                record(db,model_spec(row["pair"],row["day"],name),"I1",seal,
                       dict(net=trial["base"]["net"],stress=trial["stress"]["net"],
                            adjusted=trial["adjusted"],brier=trial["brier"],approved=False))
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
