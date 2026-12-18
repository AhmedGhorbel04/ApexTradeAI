"""Independent volatility and correlation change screens, for observation only."""
import json
import math
import statistics

from .history import History
from .market import MINUTE, PAIRS, candle

STEP = 5*MINUTE


def compare(x,y):
    if len(x)!=240 or len(y)!=240 or not all(math.isfinite(v) for v in (*x,*y)):
        raise ValueError("Need two aligned series")
    def stats(a,b):
        vols = [statistics.stdev(s) for s in (a,b)]
        if min(vols)<1e-9:
            raise ValueError("Degenerate market")
        return vols,statistics.correlation(a,b)
    ref,before = stats(x[:180],y[:180])
    recent,after = stats(x[180:],y[180:])
    ratios = {p:b/a for p,a,b in zip(PAIRS,ref,recent,strict=True)}
    return dict(volatility_ratio=ratios,correlation_change=after-before,
                changed=[p for p,v in ratios.items() if v>=2 or v<=0.5],
                decoupling=abs(after-before)>=0.4)


def observe(history,cutoff):
    end = cutoff//STEP*STEP
    first = end-241*STEP
    series = []
    for pair in PAIRS:
        rows = history.bars(pair,first,end,5)
        if len(rows)!=241:
            return dict(status="incomplete")
        closes = []
        for i,row in enumerate(rows):
            t,_,_,_,c,v = candle(row)
            if t!=first+i*STEP or not v:
                return dict(status="invalid")
            closes.append(c)
        series.append([math.log(b/a) for a,b in zip(closes,closes[1:])])
    return dict(status="measured",end=end,research_only=True,**compare(*series))


def monitor(store,now):
    status = json.loads((store.data/"status.json").read_text())
    cutoff = status.get("cutoff_ms")
    if status.get("complete") is not True or type(cutoff) is not int or not 0<=now-cutoff<=90000:
        return dict(status="stale")
    h = History(store)
    try:
        return observe(h,cutoff)
    finally:
        h.db.close()
