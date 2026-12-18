"""T2/T3. Purged horizon and feature challenges, separate from strategy admission."""
import math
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


def replay(rows,pair,window,name,targets=None,*,draws=2000):
    runs = {}
    for label,cost in (("base",1),("stress",2)):
        sim = simulate(pair,rows,name,*window,cost,targets=targets)
        stats,changes = metrics(sim,rows,*window,cost)
        stats["unresolved"] = bool(sim["open_units"])
        if targets is not None:
            stats["p"] = max(block_test(changes,k,draws) for k in (24,72))
        runs[label] = stats
    return runs


def checkpoint(store,protocol,source,spec,calculate,*,transfer=""):
    root = store.root/"reports"/"quant"/"trials"/protocol
    if root.resolve()!=root:
        raise ValueError("Linked trial directory")
    root.mkdir(parents=True,exist_ok=True)
    path = valid_path(root/(digest(spec)+".json"))
    reason = RATIONALE if protocol=="T3" else transfer
    if path.exists():
        item = receipt(path)
        if item["spec"]!=spec or item["source"]!=source or item["protocol"]!=protocol:
            raise ValueError("Mismatched trial")
    else:
        with catalog(store) as db:
            preflight(db,spec,protocol,reason)
            if transfer and db.execute("SELECT 1 FROM trials WHERE key=? AND dataset=?",
                                       (digest(spec),source)).fetchone():
                raise ValueError("No new evidence")
        item = dict(spec=spec,source=source,protocol=protocol,**calculate())
        store.admit()
        save(path,item)
    with catalog(store) as db:
        record(db,spec,protocol,source,dict(receipt=digest(item)),reason)
    return item


def passed(trial,p):
    def number(value):
        return type(value) in (float,int) and math.isfinite(value)
    loss,ref = (trial["score"][key] for key in ("brier","reference"))
    if not (all(map(number,(loss,ref,p))) and 0<=p<=0.05 and 0<=loss<ref<=1):
        return False
    for cost in ("base","stress"):
        result = trial["runs"][cost]
        net,control,dd = result["net"],trial["benchmark"][cost],result["drawdown"]
        if (not all(map(number,(net,control,dd))) or net<=max(0,control)
                or type(result["completed_trades"]) is not int or result["completed_trades"]<20
                or result["unresolved"] is not False or not 0<=dd<=0.05):
            return False
    return True


def decision(trials):
    if len(trials) not in (90,120):
        raise ValueError("Incomplete family")
    expected = {(pair,day,h,drop) for pair in PAIRS for day in (*DAYS,120)
                for h,drop in product(HORIZONS,GROUPS) if day!=120 or len(trials)==120}
    sources = {}
    for trial in trials:
        spec = trial["spec"]
        key = (spec["pair"],spec["day"],spec["parameters"]["horizon"],trial["drop"])
        label = "T3" if spec["day"]==120 else "T2"
        if (key not in expected or spec!=design(*key) or trial["protocol"]!=label
                or sources.setdefault(label,trial["source"])!=trial["source"]
                or any(not 0<=trial["runs"][k]["p"]<=1 for k in ("base","stress"))):
            raise ValueError("Invalid or repeated challenge")
        expected.remove(key)
    if len(set(sources.values()))!=len(sources):
        raise ValueError("Reused replication source")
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


def audit(parent,replication):
    """Reconcile all recorded decisions. Repeated forecasts are counts, never sample sizes."""
    trials = parent["trials"]+replication["trials"]
    if (replication["parent"]!=digest(parent) or len(parent["trials"])!=90 or len(trials)!=120
            or decision(trials)!=(replication["rows"],replication["review"])
            or decision(parent["trials"])!=(parent["rows"],parent["review"])):
        raise ValueError("Unreconciled evidence")
    report = {}
    for trial in trials:
        score = trial["score"]
        base,stress = (trial["runs"][k] for k in ("base","stress"))
        key = trial["protocol"]+"-"+str(trial["spec"]["parameters"]["horizon"])
        group = report.setdefault(key,dict(trials=0,starts=0,above=0,safe=0,no_signal=0,
            no_fill=0,trades=0,max_trades=0,better_loss=0,beats_controls=0,positive=0,
            stressed_positive=0,open_end=0,excess_drawdown=0,min_raw=1.0))
        above = sum(p>=.55 for p in score["forecasts"])
        if not 0<=score["signals"]<=above<=score["n"]:
            raise ValueError("Invalid signal counts")
        group["trials"] += 1
        group["starts"] += score["n"]
        group["above"] += above
        group["safe"] += score["signals"]
        group["no_signal"] += not score["signals"]
        group["no_fill"] += not base["fills"]
        group["trades"] += base["completed_trades"]
        group["max_trades"] = max(group["max_trades"],base["completed_trades"])
        group["better_loss"] += score["brier"]<score["reference"]
        group["beats_controls"] += all(trial["runs"][k]["net"]>max(0,trial["benchmark"][k])
                                       for k in ("base","stress"))
        group["positive"] += base["net"]>0
        group["stressed_positive"] += stress["net"]>0
        group["open_end"] += base["unresolved"] or stress["unresolved"]
        group["excess_drawdown"] += max(base["drawdown"],stress["drawdown"])>.05
        group["min_raw"] = min(group["min_raw"],max(base["p"],stress["p"]))
    return report
