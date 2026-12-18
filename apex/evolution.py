"""K1. Fixed two-generation search over data predicates and isolated funded episodes."""
import itertools
import json
import math
import statistics

import numpy as np

from .allocation import weights
from .catalog import candidate, catalog, preflight, record
from .competition import inputs
from .features import NAMES
from .forecast import read, save
from .history import History
from .lab import DAYS, backtest, matrix, spans, tensors
from .market import PAIRS
from .replay import simulate
from .storage import Storage, configure
from .validation import holm

COLUMNS = (1,13,8,7)
UNSAFE = ("thin","abnormal","uncertain")


def fires(x, rule):
    a,b = rule["cols"]
    high = x[:,a]>rule["level"][0]
    above = x[:,b]>rule["level"][1]
    if rule["reverse"]:
        above = ~above
    return high & above & np.r_[False,~above[:-1]]


def rule_spec(pair,day,a,b,reverse):
    return candidate(pair,day,dict(high=NAMES[a],crossing=NAMES[b],reverse=reverse,
                                   quantile=0.6,horizon=6,hurdle=0.0034))


def generate(x, y, check=None):
    if (len(x)!=len(y) or len(x)<100 or not np.isfinite(x).all()
            or not np.isfinite(y).all()):
        raise ValueError("Bad training input")
    levels = np.quantile(x,0.6,axis=0)

    def score(a,b,reverse):
        if check:
            check(a,b,reverse)
        rule = dict(cols=[a,b],features=[NAMES[a],NAMES[b]],reverse=reverse,
                    level=[float(levels[a]),float(levels[b])])
        edges = y[fires(x,rule),1]-0.0034
        return dict(rule,n=len(edges),score=float(np.mean(edges)) if len(edges)>=30 else None)

    def priority(rule):
        return rule["score"] if rule["score"] is not None else -math.inf
    parents = [score(a,b,False) for a,b in itertools.permutations(COLUMNS,2)]
    top = sorted(parents,key=priority,reverse=True)[:3]
    children = [score(*p["cols"],True) for p in top]
    best = max(top+children,key=priority)
    return dict(parents=parents,mutations=children,retained=[r["cols"] for r in top],
                selected=best if priority(best)>0 else None)


def plan(rows,table,day,check=None):
    train,cal,window = spans(day)
    tx,_,ty = tensors(rows,table,train)
    research = generate(tx,ty,check)
    chosen = research["selected"]
    cx,_,cy = tensors(rows,table,cal)
    x,regimes,_ = tensors(rows,table,window)
    edge = error = 0.0
    entries = []
    targets = {}
    if chosen:
        for i in np.flatnonzero(fires(cx,chosen)):
            if not entries or i>=entries[-1]+6:
                entries.append(i)
        if len(entries)>=10:
            returns = cy[entries,1]-0.0034
            edge = float(returns.mean())
            error = float(returns.std(ddof=1)/math.sqrt(len(entries)))
        horizon = 0
        for j,trigger in enumerate(fires(x,chosen)):
            if regimes[j] in UNSAFE:
                horizon = 0
            elif trigger and horizon==0:
                horizon = 6
            if horizon:
                targets[j+window[0]] = True
                horizon -= 1
    return dict(**research,calibration_entries=len(entries),edge=edge,error=error),targets


def funding(series,first,plans):
    # Estimates end at first-2, leaving a full bar before the first possible fill.
    target = weights(series,first)["target"]
    result = []
    for asset,w,plan_info in zip(series,target,plans,strict=True):
        bar = asset[first-2]
        edge,err = plan_info["edge"],plan_info["error"]
        if not all(map(math.isfinite,(edge,err,bar[4],bar[5]))) or err<0:
            raise ValueError("Invalid funding inputs")
        quality = max(0,edge-err)/(abs(edge)+err+1e-9)
        liquidity = min(1,max(0,bar[4]*bar[5]/500000))
        result.append(w*quality*liquidity)
    if sum(result)>1 or min(result)<0 or max(result)>0.8:
        raise ValueError("Unsafe funding")
    return result


def episode(series,first,shares,signals,stress):
    if (len(shares)!=2 or not all(0<=w<=0.8 for w in shares) or sum(shares)>1
            or stress not in (1,2)):
        raise ValueError("Unsafe funding")
    net = 0.0
    fills = unresolved = 0
    for pair,rows,w,plan_map in zip(PAIRS,series,shares,signals,strict=True):
        if not w:
            continue
        targets = {i:True for i in range(first-2,first+20) if plan_map.get(i,False)}
        out = simulate(pair,rows,"K1",first,first+24,stress,targets=targets,balance=w*10000)
        reserve = out["open_units"]*rows[first+23][4]*(1-(1-0.0007*stress)*(1-0.001*stress))
        net += w*out["net_marked_return"]-reserve/10000
        fills += len(out["fills"])
        unresolved += int(out["open_units"]>0)
    return dict(net=net,fills=fills,unresolved=unresolved)


def evaluate(data,tables,day,store):
    window = spans(day)[2]
    with catalog(store) as db:
        def checked(pair,rows,table):
            def gate(a,b,reverse):
                preflight(db,rule_spec(pair,day,a,b,reverse),"K1")
            return plan(rows,table,day,gate)
        plans,signals = zip(*(checked(p,r,t) for p,r,t in zip(PAIRS,data,tables,strict=True)))
    tests = {}
    for i,pair in enumerate(PAIRS):
        tests[pair] = dict(search=plans[i],**backtest(pair,data[i],window,"K1",signals[i]))
    daily = []
    for first in range(*window,24):
        funded = funding(data,first,plans)
        entry = dict(first=first,weights=funded)
        for name,w in (("equal",[0.5,0.5]),("adaptive",funded)):
            entry[name] = {k:episode(data,first,w,signals,m) for m,k in enumerate(("base","stress"),1)}
        daily.append(entry)
    return dict(tests=tests,daily=daily)


def summarize(folds):
    runs = [r["tests"][pair] for r in folds for pair in PAIRS]
    if len(runs)!=6 or [r["day"] for r in folds]!=list(DAYS):
        raise ValueError("Incomplete evolution")
    adjusted = holm([r["p"] for r in runs]+[1.0]*102)
    for r,p in zip(runs,adjusted[:6],strict=True):
        r["adjusted"] = p
    daily = [day for fold in folds for day in fold["daily"]]
    profiles = {}
    for name in ("equal","adaptive"):
        for mode in ("base","stress"):
            vals = [day[name][mode] for day in daily]
            profiles[name+"_"+mode] = dict(mean=statistics.mean(v["net"] for v in vals),
                trades=sum(v["fills"] for v in vals),open_legs=sum(v["unresolved"] for v in vals))
    return dict(attempts=108,unique_fits=90,selections=sum(r["search"]["selected"] is not None for r in runs),
                positive=sum(r["base"]["net"]>0 for r in runs),
                significant=sum(r["adjusted"]<=0.05 for r in runs),
                allocated=sum(sum(v["weights"])>0 for v in daily),days=len(daily),
                portfolio=profiles,approved=False)


def run(history):
    store = history.storage
    store.admit()
    data,_,seal = inputs(store,history)
    folder = store.root/"reports/K1"
    folder.mkdir(exist_ok=True)
    final = folder/"report.json"
    tables = None
    folds = []
    for day in DAYS:
        file = folder/f"{day}.json"
        if not file.exists():
            if final.exists():
                raise ValueError("Missing sealed fold")
            store.admit()
            if tables is None:
                tables = [matrix(data[i],data[1-i]) for i in range(2)]
            save(file,dict(source=seal,day=day,**evaluate(data,tables,day,store)))
        item = read(file)
        if item["source"]!=seal or item["day"]!=day:
            raise ValueError("Changed input")
        folds.append(item)
    report = dict(result=summarize(folds),folds=folds)
    if not final.exists():
        save(final,report)
    if read(final)!=report:
        raise ValueError("Changed search")
    with catalog(store) as db:
        for fold in folds:
            for pair,trial in fold["tests"].items():
                search = trial["search"]
                for rule in search["parents"]+search["mutations"]:
                    spec = rule_spec(pair,fold["day"],*rule["cols"],rule["reverse"])
                    result = dict(training=rule["score"],count=rule["n"],approved=False,
                                  selected=rule==search["selected"])
                    if result["selected"]:
                        result.update(net=trial["base"]["net"],adjusted=trial["adjusted"])
                    record(db,spec,"K1",seal,result)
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
