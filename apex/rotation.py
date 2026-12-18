"""Q1, Q2 and M2 descriptive studies. No orders or trading scores are produced."""
import math
from datetime import UTC, datetime
from statistics import mean,median

from .archive import HOUR,digest
from .context_history import as_of as context
from .forward import START,END,check
from .market import DAY,MINUTE,PAIRS
from .universe import as_of

BEGIN = END+DAY
WEEK = 7*DAY
BOOK_BEGIN = int(datetime(2026,12,19,tzinfo=UTC).timestamp()*1000)
BOOK_WEEKS = 4


def cross_section(six,one,now,exit_point):
    if not all((six,one,now)):
        return None
    left,prior,base = [r["universe"] for r in (six,one,now)]
    names = sorted(left.keys() & prior.keys() & base.keys())
    if len(names)<10:
        return None
    strength = {k:[base[k]["price"]/q[k]["price"]-1 for q in (prior,left)] for k in names}
    cut = [max(0,median(column)) for column in zip(*strength.values())]
    eligible = [k for k in names if all(v>c for v,c in zip(strength[k],cut))]
    leaders = sorted(eligible,key=lambda k:(-sum(strength[k]),k))[:len(names)//5]
    future = exit_point["universe"] if exit_point else {}

    def group(symbols,conservative):
        net = []
        for k in symbols:
            if k in future:
                cost = (30+(base[k]["spread"]+future[k]["spread"])/2)/10000
                net.append(future[k]["price"]/base[k]["price"]-1-cost)
        missing = len(symbols)-len(net)
        wins = sum(r>0 for r in net)
        return dict(n=len(symbols),missing=missing,wins=wins,mean=mean(net) if net else None,
                    bounded_hits=wins if conservative else wins+missing)
    return dict(leaders=leaders,selected=group(leaders,True),rest=group([k for k in names if k not in leaders],False),
                excluded=len(base)-len(names))


def books(h,start,end,step,*,strict=False):
    points = {p:[] for p in PAIRS}
    for day in range(start,end,DAY):
        h.storage.admit()
        bars = {p:h.day(p,day//DAY) for p in PAIRS}
        for t in range(day,day+DAY,step):
            point = context(h,t)
            if not point:
                continue
            for pair,book in point["books"].items():
                if strict:
                    observed, received = book["observed"], point["observed_ms"]
                    if (type(observed) is not int or type(received) is not int or
                            not t-15*MINUTE<=observed<=received<=t or observed==t):
                        continue
                b = bars[pair]
                if any(j not in b for j in range(t+MINUTE,t+step,MINUTE)):
                    continue
                x,s,d = book["imbalance"],book["spread_bps"],book["depth_usdt"]
                if not (-1<=x<=1 and 0<s<=20000 and 0<d and math.isfinite(d)):
                    raise ValueError("Bad book")
                r = b[t+step-MINUTE][4]/b[t+MINUTE][1]-1
                row = dict(t=t,observed=book["observed"],imbalance=x,depth=d,spread=s,
                           change=r,clears=r>(30+s)/10000)
                if strict:
                    row["received"] = received
                points[pair].append(row)
    return dict(points=points,expected=(end-start)//step,source=digest(points),approved=False)


def pilot(h):
    return books(h,START-DAY,START,15*MINUTE)


def book_week(h,number,now):
    start = BOOK_BEGIN+number*WEEK
    end = start+WEEK
    if not 0<=number<BOOK_WEEKS or now<end+HOUR:
        raise ValueError("Unsettled or unregistered book week")
    result = books(h,start,end,15*MINUTE,strict=True)
    expected = result["expected"]
    coverage = {p:len(rows)/expected for p,rows in result["points"].items()}
    missing = {p:expected-len(rows) for p,rows in result["points"].items()}

    def summarize(rows,positive):
        group = [r for r in rows if (r["imbalance"]>0)==positive]
        return dict(n=len(group),change=mean(r["change"] for r in group) if group else None,
                    clearance=mean(r["clears"] for r in group) if group else None)

    groups = None
    if all(coverage[p]>=0.90 for p in PAIRS):
        groups = {p:dict(positive=summarize(rows,True),nonpositive=summarize(rows,False))
                  for p,rows in result["points"].items()}
    return dict(start=start,end=end,coverage=coverage,missing=missing,groups=groups,**result)


def weekly(h,number,now):
    start = BEGIN+number*WEEK
    end = start+WEEK
    if not 0<=number<8 or now<end+HOUR:
        raise ValueError("Unsettled or unregistered block")
    snaps = {t:check(as_of(h,t,7*MINUTE),t) for t in range(start-6*HOUR,end+HOUR,HOUR)}
    hourly = []
    previous = None
    for t in range(start,end,HOUR):
        sample = cross_section(*(snaps[t+k*HOUR] for k in (-6,-1,0,1)))
        if sample is None:
            previous = None
            continue
        current = set(sample["leaders"])
        hourly.append(dict(t=t,added=len(current-previous) if previous is not None else None,**sample))
        previous = current
    bounds = {}
    for group in ("selected","rest"):
        counts = {k:sum(r[group][k] for r in hourly) for k in ("n","missing","wins","bounded_hits")}
        bounds[group] = dict(**counts,bound=counts["bounded_hits"]/counts["n"] if counts["n"] else None)
    return dict(start=start,end=end,source=digest(list(snaps.values())),hourly=hourly,bounds=bounds,
                missing_hours=168-len(hourly),books=books(h,start,end,HOUR),approved=False)
