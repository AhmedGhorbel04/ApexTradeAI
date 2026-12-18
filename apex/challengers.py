"""T2/T3. Purged horizon and feature challenges, separate from strategy admission."""
from itertools import product

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .archive import ALLOCATION_START, PAGE, digest, read
from .catalog import candidate, catalog, preflight, record
from .competition import inputs
from .continuity import valid_path
from .forecast import read as receipt, save
from .lab import DAYS, matrix
from .market import DAY, PAIRS
from .postmortem import describe
from .replay import STRATEGIES, simulate
from .study import block_test, metrics
from .validation import holm

ORIGIN = ALLOCATION_START-200*DAY
ARCHIVE = "eb7b41cbf1ebf81e2366bb581cab18cbeb51da10526a81640090d67471933468"
GROUPS = {"full":(), "trend":(0,1,2,3,4,5,11,14), "volatility":(6,7,9),
          "activity":(8,10), "relative":(12,13,15)}
HORIZONS = (1,6,24)
RATIONALE = "Frozen transfer check on disjoint pre-D history with no selection by development outcome."


def sample(history,protocol):
    if protocol=="T2":
        return inputs(history.storage,history)[0]
    if protocol!="T3":
        raise ValueError("Unregistered archive")
    data = [read(history,p,0,200,ORIGIN) for p in PAIRS]
    pages = {p:[digest(rows[i:i+PAGE]) for i in range(0,len(rows),PAGE)]
             for p,rows in zip(PAIRS,data,strict=True)}
    if digest(pages)!=ARCHIVE:
        raise ValueError("Replication archive changed")
    return data


def table(rows,other):
    x,zones = matrix(rows,other)
    ratio = np.log([r[4] for r in rows])-np.log([r[4] for r in other])
    windows = np.lib.stride_tricks.sliding_window_view(ratio,49)
    prev = windows[:,:48]
    z = (windows[:,48]-prev.mean(axis=1))/np.maximum(prev.std(axis=1),1e-10)
    return np.column_stack((x,z)),zones


def design(pair,day,horizon,drop):
    columns = [i for i in range(16) if i not in GROUPS[drop]]
    return candidate(pair,day,dict(family="lagged_open_logistic",horizon=horizon,lag=2,
        columns=columns,ratio_hours=48,regularization=0.1,hurdle=0.0034,threshold=0.55,
        embargo=24,stride=horizon))


def indices(day,end,horizon):
    if horizon not in HORIZONS or day not in (*DAYS,120) or end<=(day+1)*24+horizon+2:
        raise ValueError("Invalid challenge window")
    return np.arange(48,day*24-2-horizon),np.arange((day+1)*24,end-2-horizon,horizon)


def predict(features,opens,spec,end):
    x,regime = features
    opts = spec["parameters"]
    h = opts["horizon"]
    train,test = indices(spec["day"],end,h)
    def labels(i):
        return opens[i+2+h]/opens[i+2]-1>opts["hurdle"]
    y = labels(train)
    model = make_pipeline(StandardScaler(),LogisticRegression(alpha=1/opts["regularization"],max_iter=500))
    model.fit(x[train-48][:,opts["columns"]],y)
    if model[-1].n_iter_.max()>=500:
        raise ValueError("Unconverged logistic model")
    prob = model.predict_proba(x[test-48][:,opts["columns"]])[:,1]
    if not np.isfinite(prob).all():
        raise ValueError("Invalid probabilities")
    safe = ~np.isin(regime[test-48],["abnormal","uncertain","thin"])
    active = test[(prob>=opts["threshold"]) & safe]
    targets = {int(i)+offset:True for i in active for offset in range(h)}
    actual = labels(test)
    # The diagnostic ratio uses closed features only and never changes the policy.
    z = x[test-48,15]
    tails = np.abs(z)>=2
    future = x[test+h-48,15]
    return targets,dict(n=len(test),signals=len(active),brier=float(np.mean((actual-prob)**2)),
        reference=float(np.mean((actual-y.mean())**2)),prevalence=float(y.mean()),
        relative_extremes=int(tails.sum()),narrower=int((tails & (abs(future)<abs(z))).sum()),
        forecasts=prob.tolist(),outcomes=actual.tolist())


def replay(rows,pair,window,name,targets=None):
    runs = {}
    for label,cost in (("base",1),("stress",2)):
        sim = simulate(pair,rows,name,*window,cost,targets=targets)
        stats,changes = metrics(sim,rows,*window,cost)
        stats["unresolved"] = bool(sim["open_units"])
        if targets is not None:
            stats["p"] = max(block_test(changes,k) for k in (24,72))
        runs[label] = stats
    return runs


def checkpoint(store,protocol,source,spec,calculate):
    root = store.root/"reports"/"quant"/"trials"/protocol
    if root.resolve()!=root:
        raise ValueError("Linked trial directory")
    root.mkdir(parents=True,exist_ok=True)
    path = valid_path(root/(digest(spec)+".json"))
    reason = RATIONALE if protocol=="T3" else ""
    if path.exists():
        item = receipt(path)
        if item["spec"]!=spec or item["source"]!=source or item["protocol"]!=protocol:
            raise ValueError("Mismatched trial")
    else:
        with catalog(store) as db:
            preflight(db,spec,protocol,reason)
        item = dict(spec=spec,source=source,protocol=protocol,**calculate())
        store.admit()
        save(path,item)
    with catalog(store) as db:
        record(db,spec,protocol,source,dict(receipt=digest(item)),reason)
    return item


def passed(trial,p):
    if p>0.05 or trial["score"]["brier"]>=trial["score"]["reference"]:
        return False
    for cost in ("base","stress"):
        result = trial["runs"][cost]
        if (result["net"]<=max(0,trial["benchmark"][cost]) or result["completed_trades"]<20
                or result["unresolved"] or result["drawdown"]>0.05):
            return False
    return True


def decision(trials):
    if len(trials) not in (90,120):
        raise ValueError("Incomplete family")
    # T2 assumes p=1 for all outstanding replications. T3 finalizes the entire family.
    p = [max(t["runs"][k]["p"] for k in ("base","stress")) for t in trials]
    adjusted = holm(p+[1.0]*(120-len(p)))[:len(p)]
    rows = []
    groups = {}
    for trial,prob in zip(trials,adjusted,strict=True):
        spec = trial["spec"]
        pair,h = spec["pair"],spec["parameters"]["horizon"]
        drop = trial["drop"]
        name = f"{h}h-"+("full" if drop=="full" else "without-"+drop)
        row = describe(trial["protocol"],str(spec["day"]),pair,name,"Lagged open logistic",
                       trial["runs"]["base"],trial["runs"]["stress"],prob,
                       trial["score"]["reference"],trial["score"]["brier"])
        row["review_gate"] = passed(trial,prob)
        rows.append(row)
        groups.setdefault((pair,name),[]).append(row["review_gate"])
    return rows,[list(k) for k,v in groups.items() if len(v)==4 and all(v)]


def run(history,protocol,parent=None):
    store = history.storage
    if protocol=="T3" and not parent:
        raise ValueError("Missing T2 reference")
    data = sample(history,protocol)
    source = digest(data)
    if protocol=="T3" and (not parent or parent["source"]==source or len(parent["trials"])!=90):
        raise ValueError("Missing distinct T2 reference")
    trials,controls = [],[]
    for i,pair in enumerate(PAIRS):
        rows = data[i]
        features = table(rows,data[1-i])
        opens = np.asarray([r[1] for r in rows])
        for day in DAYS if protocol=="T2" else (120,):
            end = (day+50)*24 if protocol=="T2" else 200*24
            window = ((day+1)*24,end)
            baseline = {name:replay(rows,pair,window,name) for name in STRATEGIES}
            controls.append(dict(day=day,pair=pair,runs=baseline))
            best = {cost:max(b[cost]["net"] for b in baseline.values()) for cost in ("base","stress")}
            for h,drop in product(HORIZONS,GROUPS):
                if any((store.data/k).exists() for k in ("HALT","PAUSE-SERVICE","PAUSE-RESEARCH")):
                    raise InterruptedError("Research paused")
                spec = design(pair,day,h,drop)
                def calculate():
                    targets,score = predict(features,opens,spec,end)
                    return dict(score=score,drop=drop,benchmark=best,
                                runs=replay(rows,pair,window,"challenger",targets))
                trials.append(checkpoint(store,protocol,source,spec,calculate))
    family = parent["trials"]+trials if parent else trials
    rows,review = decision(family)
    return dict(source=source,trials=trials,controls=controls,rows=rows,review=review,
                parent=digest(parent) if parent else None,approved=False)
