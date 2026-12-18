"""U1/U2. Point-in-time descriptive momentum and relative reversal, never orders."""
import math
import re
from statistics import mean, median

from .archive import HOUR, digest
from .forward import START, check
from .market import DAY, MINUTE, PAIRS, symbol
from .rotation import BEGIN, WEEK
from .universe import as_of

STEP = 15*MINUTE
WEEKS = 4
EXCLUDED = {symbol(p) for p in PAIRS}


def eligible(point):
    result = {}
    if point:
        for name,values in point["universe"].items():
            if (name in EXCLUDED or not re.fullmatch("[A-Z0-9]{2,20}USDT",name)
                    or name.endswith(("UPUSDT","DOWNUSDT","BULLUSDT","BEARUSDT"))):
                continue
            if not math.isfinite(values["volume"]) or values["volume"]<1_000_000:
                raise ValueError("Unverified volume")
            result[name] = values
    return result


def rank(prior,current):
    old,now = eligible(prior),eligible(current)
    change = {k:now[k]["price"]/old[k]["price"]-1 for k in old.keys() & now.keys()
              if old[k]["end"]<now[k]["end"]}
    if len(change)<10:
        return None
    center = median(change.values())
    names = sorted(change,key=lambda k:(change[k]-center,k))
    count = len(names)//5
    return dict(all=names,leaders=names[-count:],laggards=names[:count],
                relative={k:change[k]-center for k in names})


def measure(ranking,current,entry,exit_point):
    first,last = eligible(entry),eligible(exit_point)
    outcomes = {}
    for k in ranking["all"]:
        if k not in first or k not in last:
            continue
        a,b = first[k],last[k]
        if not (current["observed_ms"]<entry["observed_ms"]<exit_point["observed_ms"]
                and current["universe"][k]["end"]<a["end"]<b["end"]):
            continue
        r = b["price"]/a["price"]-1
        cost = (30+(a["spread"]+b["spread"])/2)/10000
        outcomes[k] = dict(raw=r,net=r-cost,stress=r-2*cost)
    if outcomes:
        market = median(x["raw"] for x in outcomes.values())
        for k,v in outcomes.items():
            gap = ranking["relative"][k]
            v["closer"] = abs(gap+v["raw"]-market)<abs(gap)
    return outcomes


def summarize(samples,key):
    count = sum(len(s["ranking"][key]) for s in samples)
    values = [s["outcomes"][k] for s in samples for k in s["ranking"][key] if k in s["outcomes"]]
    stats = dict(n=count,missing=count-len(values))
    for name in ("net","stress","closer"):
        stats[name] = dict(mean=mean(v[name] for v in values) if values else None,
                           lower_hit=sum(v[name]>0 for v in values)/count if count else None)
    return stats


def run(h,number,now):
    if number is None:
        start,end = START-DAY, START
    elif type(number) is int and 0<=number<WEEKS:
        start = BEGIN+number*WEEK
        end = start+WEEK
    else:
        raise ValueError("Unregistered breadth window")
    if now<end+HOUR:
        raise ValueError("Unsettled breadth window")
    cache = {}
    def point(t):
        if not start<=t<end:
            raise ValueError("Outside designated archive")
        if t not in cache:
            cache[t] = check(as_of(h,t,7*MINUTE),t)
        return cache[t]

    previous = None
    samples = []
    stamps = range(start+STEP,end-20*MINUTE,STEP)
    for t in stamps:
        if t%DAY==STEP:
            h.storage.admit()
        prior,current = point(t-STEP),point(t)
        ranking = rank(prior,current)
        if not ranking:
            previous = None
            continue
        entry,exit_point = point(t+5*MINUTE),point(t+20*MINUTE)
        outcomes = measure(ranking,current,entry,exit_point)
        leaders = set(ranking["leaders"])
        added = len(leaders-previous) if previous is not None else None
        samples.append(dict(t=t,added=added,ranking=ranking,outcomes=outcomes,
                            observed=[x["observed_ms"] if x else None
                                      for x in (prior,current,entry,exit_point)]))
        previous = leaders
        # Retain only the lookback and entry point needed for the next boundary.
        for stamp in list(cache):
            if stamp<t:
                del cache[stamp]
    names = sorted({k for s in samples for k in s["ranking"]["all"]})
    groups = {k:summarize(samples,k) for k in ("leaders","laggards","all")}
    return dict(start=start,end=end,expected=len(stamps),missing=len(stamps)-len(samples),
                names=names,groups=groups,source=digest(samples),samples=samples,approved=False)
