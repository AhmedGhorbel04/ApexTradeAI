"""Protocol D. Capital weights fund isolated capped simulation accounts."""
import json
import math
import statistics

from .archive import ALLOCATION_START, HOUR, digest, read
from .market import PAIRS
from .replay import simulate
from .storage import publish
from .study import block_test
from .validation import holm

RULES = ("equal", "parity", "minimum_variance", "target")


def policy(a, b, cov):
    """a and b are individual daily variances. No leverage, residual is cash."""
    if not all(map(math.isfinite,(a,b,cov))) or min(a,b)<=0 or abs(cov)>math.sqrt(a*b)+1e-12:
        raise ValueError("Invalid covariance")

    def clipped(x):
        x = min(0.8,max(0.2,x))
        return x,1-x

    x,y = clipped(math.sqrt(b)/(math.sqrt(a)+math.sqrt(b)))
    diff = a+b-2*cov
    mv = clipped((b-cov)/diff) if diff>1e-12 else (0.5,0.5)
    basket = max(x*x*a+y*y*b+2*x*y*cov,0)
    scale = min(1,0.005/max(math.sqrt(basket),1e-12))
    return dict(equal=(0.5,0.5),parity=(x,y),minimum_variance=mv,target=(x*scale,y*scale))


def weights(series, first):
    start = first-60*24-2
    if start<0:
        raise ValueError("Insufficient history")
    samples = []
    for rows in series:
        window = rows[start:first-1]
        if len(window)!=1441 or any(b[0]!=a[0]+HOUR for a,b in zip(window,window[1:])):
            raise ValueError("Noncontiguous history")
        samples.append([b[4]/a[4]-1 for a,b in zip(window,window[1:])])
    if series[0][start][0]!=series[1][start][0]:
        raise ValueError("Unaligned assets")
    x,y = samples
    return policy(24*statistics.variance(x),24*statistics.variance(y),24*statistics.covariance(x,y))


def episode(series, first, capital, stress):
    if (len(capital)!=2 or not all(0<=x<=0.8 for x in capital)
            or sum(capital)>1 or not 1<=stress<=2):
        raise ValueError("Funding limit")
    targets = {i:True for i in range(first-2,first+20)}
    end = first+24
    net = fees = 0.0
    unresolved = fills = 0
    for p,rows,w in zip(PAIRS,series,capital,strict=True):
        if w==0:
            continue
        sim = simulate(p,rows,"sleeve",first,end,stress,targets=targets,balance=10000*w)
        reserve = sim["open_units"]*rows[end-1][4]*(1-(1-0.0007*stress)*(1-0.001*stress))
        net += w*sim["net_marked_return"] - reserve/10000
        fees += sim["fees"]
        fills += len(sim["fills"])
        unresolved += sim["open_units"]>0
    return dict(net=net,fees=fees,unresolved=unresolved,fills=fills)


def evaluate_days(series, start, stop):
    results = {k:[] for k in RULES}
    for day in range(start,stop):
        first = day*24
        for name,capital in weights(series,first).items():
            results[name].append(dict(day=day,weights=capital,base=episode(series,first,capital,1),
                                      stress=episode(series,first,capital,2)))
    return results


def compare(results):
    grouped = {}
    tests = []
    equal = [r["base"]["net"] for r in results["equal"]]
    for name,entries in results.items():
        base = [r["base"]["net"] for r in entries]
        stress = [r["stress"]["net"] for r in entries]
        group = grouped[name] = dict(mean=statistics.mean(base),stress=statistics.mean(stress),
                                     episodes=len(base),unresolved=sum(
                                         e[s]["unresolved"] for e in entries for s in ("base","stress")))
        if name!="equal":
            for label,values in (("cash",base), ("equal",[x-y for x,y in zip(base,equal,strict=True)])):
                tests.append((group,label,max(block_test(values,k) for k in (3,7))))
    for (group,label,_),p in zip(tests,holm([t[2] for t in tests])):
        group[label+"_adjusted_p"] = p
    for name,g in grouped.items():
        g["follow_up"] = (name!="equal" and g["mean"]>0 and g["stress"]>0 and g["unresolved"]==0
                          and max(g["cash_adjusted_p"],g["equal_adjusted_p"])<=0.05)
    return grouped


def study(history):
    storage = history.storage
    storage.admit()
    folder = storage.root/"reports"
    folder.mkdir(exist_ok=True)
    path = folder/"study-D.json"
    seal = storage.data/"study-D.json"
    if seal.exists():
        meta = json.loads(seal.read_text())
        if meta["report"]!=digest(json.loads(path.read_text())):
            raise ValueError("Modified allocation study")
        return meta
    dev = folder/"study-D-development.json"
    if not dev.exists():
        data = [read(history,p,0,270,ALLOCATION_START) for p in PAIRS]
        report = dict(inputs=digest(data),outcomes=evaluate_days(data,61,270))
        publish(dev,json.dumps(report,allow_nan=False).encode())
    report = json.loads(dev.read_text())
    data = [read(history,p,0,360,ALLOCATION_START) for p in PAIRS]
    if digest([series[:270*24] for series in data])!=report["inputs"]:
        raise ValueError("Development inputs changed")
    results = evaluate_days(data,270,360)
    final = dict(outcomes=results,inputs=digest(data),development=digest(report))
    meta = dict(report=digest(final),comparison=compare(results),approved=False)
    publish(path,json.dumps(final,allow_nan=False).encode())
    publish(seal,json.dumps(meta,allow_nan=False).encode())
    return meta
