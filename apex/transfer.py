"""V. Bounded training-only interaction discovery with fixed independent transfer blocks."""
import math
import statistics
from itertools import combinations, product

import numpy as np

from .archive import DAY, HOUR, PAGE, digest, read
from .catalog import candidate
from .challengers import STRATEGIES, checkpoint, passed, replay, table
from .features import features
from .market import PAIRS, candle
from .postmortem import describe
from .replication import discrepancy, reconstruct
from .rotation import BEGIN
from .validation import holm, require_resolution

ORIGIN = 1640995200000
PAGES = "35966824c8c4863e5d5b182b1df7fb82394ffb92885c2efe3795eb54b8da4674"
BLOCK = 180*DAY
STARTS = {"V1-1":ORIGIN,"V1-2":ORIGIN+BLOCK,
          **{f"V2-{i+1}":BEGIN+i*BLOCK for i in range(4)}}
POLICIES = ("interaction","relative")
COLUMNS = [(i,) for i in range(16)]+list(combinations(range(16),2))
REASON = "Preregistered transfer to a new disjoint 180-day block with fixed rules and embargo."
WINDOW = (101*24,180*24)
TRAIN = np.arange(48,100*24-8,6)
TEST = np.arange(WINDOW[0],WINDOW[1]-8,6)
DRAWS = 9999
BUDGET = 24


def source(history,key,now):
    start = STARTS[key]
    if now<start+BLOCK+HOUR:
        raise ValueError("Incomplete transfer window")
    data = []
    if start<BEGIN:
        hashes = {}
        for pair in PAIRS:
            rows = read(history,pair,0,360,ORIGIN)
            hashes[pair] = [digest(rows[i:i+PAGE]) for i in range(0,len(rows),PAGE)]
            offset = (start-ORIGIN)//HOUR
            data.append(rows[offset:offset+WINDOW[1]])
        if digest(hashes)!=PAGES:
            raise ValueError("Changed V archive")
    else:
        for pair in PAIRS:
            rows = []
            for day in range(start//DAY,(start+BLOCK)//DAY):
                minutes = history.day(pair,day)
                if len(minutes)!=1440:
                    raise ValueError("Incomplete transfer day")
                for t in range(day*DAY,(day+1)*DAY,HOUR):
                    bars = [minutes[i] for i in range(t,t+HOUR,60000)]
                    rows.append(candle((t,bars[0][1],max(r[2] for r in bars),min(r[3] for r in bars),
                                        bars[-1][4],math.fsum(r[5] for r in bars))))
            data.append(rows)
    for rows in data:
        if len(rows)!=WINDOW[1] or any(r[0]!=start+i*HOUR for i,r in enumerate(rows)):
            raise ValueError("Misaligned transfer data")
    return data


def design(pair,policy):
    if policy not in POLICIES:
        raise ValueError("Unregistered selection rule")
    return candidate(pair,100,dict(family="pooled_regime_frequency",selection=policy,
        features=16,horizon=6,lag=2,stride=6,embargo=24,hurdle=.0034,threshold=.55,prior=100))


def priority(x,y):
    # Select consistent association before looking at any validation observations.
    values = np.column_stack([x[:,i].prod(axis=1) for i in COLUMNS])
    parts = []
    for chunk in np.array_split(np.arange(len(y)),2):
        a,b = values[chunk]-values[chunk].mean(0),y[chunk]-y[chunk].mean()
        den = np.sqrt((a*a).sum(0)*(b@b))
        parts.append(np.divide(b@a,den,out=np.zeros_like(den),where=den>0))
    left,right = parts
    strength = np.where(left*right>0,np.minimum(abs(left),abs(right)),0)
    order = np.argsort(-strength,kind="stable")[:5]
    return [dict(feature=list(COLUMNS[k]),strength=float(strength[k]),
                 left=float(left[k]),right=float(right[k])) for k in order]


def predict(inputs,opens,policy):
    x,zones = inputs
    def outcome(i):
        return opens[i+8]/opens[i+2]-1>.0034
    y = outcome(TRAIN)
    if not np.isfinite(x).all() or not 0<y.mean()<1:
        raise ValueError("Degenerate transfer data")
    ranked = priority(x[TRAIN-48],y) if policy=="interaction" else []
    feature = ranked[0]["feature"] if ranked else [15]
    values = x[:,feature].prod(axis=1)
    threshold = float(np.median(values[TRAIN-48]))
    bins = values>threshold
    train_zones = zones[TRAIN-48]
    probs = {}
    for side in (False,True):
        match = bins[TRAIN-48]==side
        pooled = (y[match].sum()+100*y.mean())/(100+match.sum())
        probs[side] = float(pooled)
        for zone in set(train_zones):
            group = match & (train_zones==zone)
            probs[side,zone] = float((y[group].sum()+100*pooled)/(100+group.sum()))
    p = np.array([probs.get((bins[j],zones[j]),probs[bins[j]]) for j in TEST-48])
    safe = ~np.isin(zones[TEST-48],["abnormal","uncertain","thin"])
    active = TEST[(p>=.55)&safe]
    targets = {int(t)+k:True for t in active for k in range(6)}
    actual = outcome(TEST)
    return targets,dict(n=len(TEST),signals=len(active),ranking=ranked,feature=feature,
        threshold=threshold,prevalence=float(y.mean()),shift=float(actual.mean()-y.mean()),
        calibration=float(p.mean()-actual.mean()),brier=float(np.mean((actual-p)**2)),
        reference=float(np.mean((actual-y.mean())**2)),forecasts=p.tolist(),outcomes=actual.tolist())


def replicate(rows,peer,trial):
    """Scalar reconstruction from candles, independent of the vectorized fit and replay."""
    score = trial["score"]
    column = score["feature"]
    def point(i):
        vals,zone,_ = features(rows,peer,i)
        ratio = [math.log(rows[j][4])-math.log(peer[j][4]) for j in range(i-48,i+1)]
        z = (ratio[-1]-statistics.mean(ratio[:-1]))/max(1e-10,statistics.pstdev(ratio[:-1]))
        return (*vals,z),zone,bool(rows[i+8][1]/rows[i+2][1]-1>.0034)
    train = [point(i) for i in range(48,2392,6)]
    if trial["spec"]["parameters"]["selection"]=="interaction":
        def association(indices):
            def corr(part):
                values = [math.prod(x[k] for k in indices) for x,_,_ in part]
                if min(values)==max(values):
                    return 0
                return statistics.correlation(values,[int(y) for _,_,y in part])
            mid = (len(train)+1)//2
            a,b = corr(train[:mid]),corr(train[mid:])
            return min(abs(a),abs(b)) if a*b>0 else 0
        if list(max(COLUMNS,key=association))!=column:
            raise ValueError("Unreplicated feature choice")
    elif column!=[15]:
        raise ValueError("Invalid relative benchmark")
    def value(x):
        return math.prod(x[k] for k in column)
    cut = statistics.median(value(x) for x,_,_ in train)
    rate = statistics.mean(y for _,_,y in train)
    if abs(cut-score["threshold"])>1e-10 or rate!=score["prevalence"]:
        raise ValueError("Inconsistent training receipt")
    records = [(value(x)>cut,z,y) for x,z,y in train]
    targets = set()
    errors = []
    for i,p,actual in zip(range(2424,4312,6),score["forecasts"],score["outcomes"],strict=True):
        x,z,y = point(i)
        matches = [(r,a) for b,r,a in records if b==(value(x)>cut)]
        q = (sum(a for _,a in matches)+100*rate)/(100+len(matches))
        group = [a for r,a in matches if r==z]
        pred = (sum(group)+100*q)/(100+len(group))
        if y!=actual or not 0<=p<=1 or abs(p-pred)>1e-12:
            raise ValueError("Unreplicated prediction")
        errors.append((y-pred)**2)
        if pred>=.55 and z not in ("abnormal","uncertain","thin"):
            targets.update(range(i,i+6))
    if (len(targets)!=6*score["signals"] or abs(statistics.mean(errors)-score["brier"])>1e-12
            or abs(statistics.mean((a-rate)**2 for a in score["outcomes"])-score["reference"])>1e-12):
        raise ValueError("Unreplicated score")
    return [discrepancy(reconstruct(rows,trial["spec"]["pair"],100,"forecast",cost,
            targets=targets,stop=4320),trial["runs"][label]) for cost,label in enumerate(("base","stress"),1)]


def evaluate(results):
    keys = list(STARTS)[:len(results)]
    if not results or len(set(r["source"] for r in results))!=len(results) or len(keys)!=len(results):
        raise ValueError("Invalid transfer blocks")
    trials = []
    for key,result in zip(keys,results,strict=True):
        expected = [design(p,m) for p,m in product(PAIRS,POLICIES)]
        if ([t["spec"] for t in result["trials"]]!=expected or result["start"]!=STARTS[key]
                or any(t["source"]!=result["source"] or t["protocol"]!=key for t in result["trials"])):
            raise ValueError("Inconsistent transfer block")
        trials.extend(result["trials"])
    probs = [t["runs"][label]["p"] for t in trials for label in ("base","stress")]
    if any(not 0<=p<=1 for p in probs):
        raise ValueError("Invalid transfer probabilities")
    adjusted = holm([max(a,b) for a,b in zip(probs[::2],probs[1::2],strict=True)]
                    +[1.]*(BUDGET-len(trials)))
    rows = []
    for trial,p in zip(trials,adjusted[:len(trials)],strict=True):
        score,spec = trial["score"],trial["spec"]
        row = describe(trial["protocol"],"100",spec["pair"],spec["parameters"]["selection"],
            "Pooled regime frequency",trial["runs"]["base"],trial["runs"]["stress"],p,
            score["reference"],score["brier"])
        row["review_gate"] = passed(trial,p)
        rows.append(row)
    return rows


def run(history,key,now,parents):
    require_resolution(BUDGET,DRAWS)
    if len(parents)!=list(STARTS).index(key):
        raise ValueError("Missing transfer ancestry")
    data = source(history,key,now)
    stamp = digest(data)
    if parents:
        evaluate(parents)
    if any(r["source"]==stamp or r["start"]+BLOCK>STARTS[key] for r in parents):
        raise ValueError("Overlapping transfer sample")
    store = history.storage
    result = dict(start=STARTS[key],source=stamp,trials=[],controls={},checks=[],approved=False)
    for j,pair in enumerate(PAIRS):
        rows,peer = data[j],data[1-j]
        inputs = table(rows,peer)
        opens = np.array([r[1] for r in rows])
        controls = {name:replay(rows,pair,WINDOW,name) for name in STRATEGIES}
        result["controls"][pair] = controls
        best = {label:max(c[label]["net"] for c in controls.values()) for label in ("base","stress")}
        for policy in POLICIES:
            if any((store.data/k).exists() for k in ("HALT","PAUSE-SERVICE","PAUSE-RESEARCH")):
                raise InterruptedError("Research paused")
            spec = design(pair,policy)
            def calculate():
                targets,score = predict(inputs,opens,policy)
                return dict(score=score,benchmark=best,
                            runs=replay(rows,pair,WINDOW,"challenger",targets,draws=DRAWS))
            trial = checkpoint(store,key,stamp,spec,calculate,transfer=REASON if parents else "")
            result["checks"].append(replicate(rows,peer,trial))
            result["trials"].append(trial)
    result["rows"] = evaluate([*parents,result])
    return result


def review(store,results):
    """A prefix may disqualify a family but can never qualify it for shadow."""
    from .registry import register, registry
    rows = evaluate(results)
    if results[-1]["rows"]!=rows:
        raise ValueError("Inconsistent research leaderboard")
    if len(results)!=len(STARTS):
        return
    import time
    from contextlib import closing
    from .history import History
    history = History(store)
    with closing(history.db):
        verify(history,results,time.time_ns()//1000000)
    with registry(store) as db:
        for i,(pair,policy) in enumerate(product(PAIRS,POLICIES)):
            trials = [r["trials"][i] for r in results]
            selected = rows[i::4]
            evidence = dict(source=digest(trials),independent=True,
                all_folds=all(r["review_gate"] for r in selected),
                adjusted_p=max(r["p"] for r in selected),
                stress_net=min(r["stress"] for r in selected),
                excess=min(t["runs"][k]["net"]-t["benchmark"][k]
                           for t in trials for k in ("base","stress")),
                drawdown=max(t["runs"][k]["drawdown"] for t in trials for k in ("base","stress")),
                brier_gain=min(r["reference"]-r["brier"] for r in selected))
            register(db,f"V-{pair}-{policy}",evidence)


def verify(history,results,now):
    from .forecast import read as receipt
    from .research_queue import folder
    errors = []
    for i,result in enumerate(results):
        key = list(STARTS)[i]
        data = source(history,key,now)
        if digest(data)!=result["source"] or evaluate(results[:i+1])!=result["rows"]:
            raise ValueError("Changed transfer ancestry")
        for j,pair in enumerate(PAIRS):
            rows = data[j]
            controls = result["controls"][pair]
            for name in STRATEGIES:
                for cost,label in enumerate(("base","stress"),1):
                    errors.append(discrepancy(reconstruct(rows,pair,100,name,cost,stop=4320),
                                              controls[name][label]))
            for trial in result["trials"][2*j:2*j+2]:
                path = folder(history.storage)/"trials"/key/(digest(trial["spec"])+".json")
                if path.resolve()!=path or receipt(path)!=trial:
                    raise ValueError("Missing or changed transfer receipt")
                if any(trial["benchmark"][k]!=max(c[k]["net"] for c in controls.values())
                       for k in ("base","stress")):
                    raise ValueError("Changed transfer benchmark")
                errors.extend(replicate(rows,data[1-j],trial))
    if not errors:
        raise ValueError("Missing evidence")
    return dict(paths=len(errors),maximum={k:max(d[k] for d in errors) for k in errors[0]})


if __name__=="__main__":
    import time
    from contextlib import closing
    from .history import History
    from .research_queue import folder, load
    from .storage import Storage, configure

    configure()
    history = History(Storage())
    with closing(history.db):
        items = [r["result"] for k in STARTS if (r:=load(folder(history.storage),k))]
        print(verify(history,items,time.time_ns()//1000000))
