"""Prospective scanner diagnostics C. No one-shot signal is a trade."""
import json
import math
import statistics
import time
from datetime import UTC,datetime

from .archive import HOUR,digest
from .storage import publish
from .study import block_test
from .universe import as_of
from .validation import holm

START = int(datetime(2026,12,18,tzinfo=UTC).timestamp()*1000)
STEP = 6*HOUR
PILOT = 28
COUNT = 84
END = START+(PILOT+COUNT)*STEP
VARIANTS = ("full","without_relative","without_depth","without_range")
FILTERS = dict(min_volume_usdt=1000000,min_depth_usdt=100,max_spread_bps=15,
               max_range=0.4,min_move=0.01,fee_bps=10,slippage_bps=5,max_results=20,
               refresh_seconds=300)


def selected(snapshot, variant):
    if variant not in VARIANTS:
        raise ValueError("Unregistered screen")
    universe = snapshot["universe"]
    median = statistics.median(v["move"] for v in universe.values())
    ranking = []
    for name,x in universe.items():
        raw = x["move"]
        strength = raw if variant=="without_relative" else min(raw,raw-median)
        margin = strength-(30+x["spread"])/10000
        if margin<=0.01:
            continue
        weight = 1 if variant=="without_depth" else min(1,math.sqrt(x["depth"]/1000))
        width = 1 if variant=="without_range" else max(0.001,x["width"])
        ranking.append((name,margin*weight/width))
    ranking.sort(key=lambda r:(-r[1],r[0]))
    names = [k for k,_ in ranking[:5]]
    if variant=="full" and names!=[r["symbol"] for r in snapshot["watchlist"][:5]]:
        raise ValueError("Registered ranking changed")
    return names


def check(snapshot,t):
    if not snapshot or not snapshot.get("universe") or snapshot.get("filters")!=FILTERS:
        return None
    observed = snapshot["observed_ms"]
    if not 0<=t-observed<=420000:
        raise ValueError("Noncausal or stale sample")
    for v in snapshot["universe"].values():
        if not (0<=observed-v["end"]<=90000 and 0<v["price"]<1e12
                and 0<=v["spread"]<=15 and 0<=v["width"]<=0.4 and v["depth"]>=100
                and all(math.isfinite(v[k]) for k in ("depth","move","price"))):
            raise ValueError("Unusable observation")
    return snapshot


def lift(left,right,variant,stress=1):
    if not left or not right:
        return dict(complete=False,alerts=0,losses=0,censored=0,excess=-1)
    names = selected(left,variant)
    outcomes = {}
    for name,x in left["universe"].items():
        y = right["universe"].get(name)
        if y is None:
            outcomes[name] = None
        else:
            cost = stress*(30+(x["spread"]+y["spread"])/2)/10000
            outcomes[name] = y["price"]/x["price"]-1>cost
    wins = sum(outcomes[k] is True for k in names)
    losses = sum(outcomes[k] is False for k in names)
    missing = len(names)-wins-losses
    # Deliberately pessimistic for the screen and optimistic for its control.
    upper = sum(v is not False for v in outcomes.values())/len(outcomes)
    return dict(complete=True,alerts=len(names),losses=losses,censored=missing,
                excess=wins/len(names)-upper if names else 0)


def compare(snapshots):
    if len(snapshots)!=COUNT+1:
        raise ValueError("Wrong study length")
    results = {}
    for key in VARIANTS:
        windows = [lift(x,y,key) for x,y in zip(snapshots,snapshots[1:])]
        excess = [w["excess"] for w in windows]
        stress = [lift(x,y,key,2)["excess"] for x,y in zip(snapshots,snapshots[1:])]
        results[key] = dict(complete=sum(w["complete"] for w in windows),
                            emitting=sum(w["alerts"]>0 for w in windows),
                            alerts=sum(w["alerts"] for w in windows),
                            false_alerts=sum(w["losses"] for w in windows),
                            censored=sum(w["censored"] for w in windows),
                            mean_lift=statistics.mean(excess),stress_lift=statistics.mean(stress),
                            p=max(block_test(excess,b) for b in (4,8)))
    for result,p in zip(results.values(),holm([v["p"] for v in results.values()])):
        result.update(adjusted_p=p, further_study=(result["complete"]>=80 and result["emitting"]>=60
                      and min(result["mean_lift"],result["stress_lift"])>0 and p<=0.05))
    return results


def review(history):
    storage = history.storage
    now = time.time_ns()//1000000
    progress = dict(start=START,end=END,finished_windows=min(COUNT+PILOT,max(0,(now-START)//STEP)),
                    status="pending",activation=False)
    if now<END:
        return progress
    with storage.lock("observer"):
        storage.admit()
        path = storage.root / "reports/study-C.json"
        if path.exists():
            report = json.loads(path.read_text())
            if digest(report["result"])!=report["checksum"]:
                raise ValueError("Changed evaluation")
            return report["result"]
        snapshots = []
        for j in range(PILOT, PILOT+COUNT+1):
            boundary = START+j*STEP
            snapshots.append(check(as_of(history,boundary,420000),boundary))
        progress.update(status="closed",input=digest(snapshots),screens=compare(snapshots))
        path.parent.mkdir(exist_ok=True)
        publish(path,json.dumps(dict(result=progress,checksum=digest(progress)),allow_nan=False).encode())
        return progress
