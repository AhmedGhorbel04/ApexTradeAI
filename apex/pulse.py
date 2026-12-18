"""Descriptive changes on three consecutive screened snapshots. No broker path."""
import math
import re
import statistics

from .history import History
from .market import MINUTE
from .universe import as_of


def robust(values,floor):
    center = statistics.median(values)
    scale = max(floor,1.4826*statistics.median(abs(x-center) for x in values))
    return center,scale


def valid(item, observed):
    fields = ("price","volume","depth","spread","width")
    return (type(item["end"]) is int and 0<=observed-item["end"]<=90000
            and all(type(item[k]) in (float,int) and math.isfinite(item[k]) for k in fields)
            and 0<item["price"]<1e12 and 1e6<=item["volume"]<1e18
            and 100<=item["depth"]<1e18 and 0<=item["spread"]<=15 and 0<=item["width"]<=0.4)


def compare(points,now):
    out = dict(status="insufficient",research_only=True,watch=[],comparable=0)
    if len(points)!=3 or not all(points):
        return out
    times = [p["observed_ms"] for p in points]
    if (not 0<=now-times[-1]<=7*MINUTE or any(not 4*MINUTE<=b-a<=8*MINUTE
            for a,b in zip(times,times[1:]))):
        return out
    markets = [p["universe"] for p in points]
    if any(len(m)>20000 for m in markets):
        raise ValueError("Excessive universe")
    samples = []
    for name in sorted(set.intersection(*(set(m) for m in markets))):
        if not re.fullmatch("[A-Z0-9]{2,20}USDT",name):
            continue
        a,b,c = (m[name] for m in markets)
        if not all(valid(r,t) for r,t in zip((a,b,c),times)):
            continue
        if not all(2*MINUTE<=v["end"]-u["end"]<=10*MINUTE for u,v in ((a,b),(b,c))):
            continue
        def rate(u,v,key):
            return (math.log(v[key])-math.log(u[key]))*5*MINUTE/(v["end"]-u["end"])
        change = rate(b,c,"price")
        samples.append(dict(symbol=name,change=change,acceleration=change-rate(a,b,"price"),
                            turnover=rate(b,c,"volume"),depth=c["depth"],spread=c["spread"],
                            depth_change=c["depth"]/b["depth"]-1,range_change=c["width"]-b["width"]))
    out.update(observed=times[-1],eligible=len(markets[-1]),comparable=len(samples))
    if len(samples)<10:
        return out
    # Rotation uses only the common cohort of these three as-of snapshots.
    previous = [s["change"]-s["acceleration"] for s in samples]
    latest = [s["change"] for s in samples]
    def leaders(changes):
        k = max(1,len(changes)//5)
        boundary = sorted(changes,reverse=True)[k-1]
        return {i for i,v in enumerate(changes) if v>=boundary and v>0}
    old,new = leaders(previous),leaders(latest)
    out["breadth"] = dict(
        advancing=sum(v>0 for v in latest)/len(samples),
        prior=sum(v>0 for v in previous)/len(samples),
        membership=len(samples)/len(markets[-1]),
        median_depth_change=statistics.median(s["depth_change"] for s in samples),
        new_leaders=len(new-old),retained=len(new&old),
        confirmations=sum(s["change"]>0 and s["turnover"]>0 and s["depth_change"]>=0
                          for s in samples))
    center,scale = robust([s["change"] for s in samples],0.0005)
    growth,dispersion = robust([s["turnover"] for s in samples],0.0005)
    movers = []
    thin = 0
    for s in samples:
        strength = (s["change"]-center)/scale
        turnover = (s["turnover"]-growth)/dispersion
        if s["depth"]<500 or s["depth_change"]< -0.5 or s["spread"]>10:
            thin += 1
            continue
        # Never treat a single outlier, an accelerating collapse or a spike as a long signal.
        if (not 0<s["change"]<0.1 or strength<2 or s["acceleration"]<=0
                or turnover<1 or s["turnover"]<=0):
            continue
        margin = s["change"]-(30+s["spread"])/10000
        if margin<=0:
            continue
        score = min(5,strength)*min(4,turnover)*min(1,math.sqrt(s["depth"]/5000))*margin
        movers.append(dict(**s,priority=score,relative_z=strength,turnover_z=turnover))
    movers.sort(key=lambda v:(-v["priority"],v["symbol"]))
    out.update(status="sampled",watch=movers[:10],thin=thin,
               falling=sum(s["change"]<center-2*scale and s["change"]<0 for s in samples),
               median_change=center)
    return out


def sample(storage,now):
    h = History(storage)
    try:
        points = []
        t = now
        for age in (7,4,4):
            point = as_of(h,t,age*MINUTE)
            if point is None:
                break
            points.append(point)
            t = point["observed_ms"]-4*MINUTE
        return compare(points[::-1],now)
    finally:
        h.db.close()
