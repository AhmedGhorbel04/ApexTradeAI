"""Development-only asset risk diagnostics. No trading or holdout access."""
import json
import math
import statistics

from .archive import MODEL_START, digest, read
from .features import features
from .market import DAY, PAIRS
from .statistics import block_risk
from .storage import publish


def samples(rows, peer):
    """Pair the end-of-day state with the subsequent close-to-close move."""
    if len(rows)!=len(peer) or len(rows)%24 or not rows or rows[0][0]%DAY:
        raise ValueError("Invalid daily boundaries")
    result = []
    for index in range(71,len(rows)-24,24):
        _,trend,vol = features(rows,peer,index)
        if rows[index+24][0]-rows[index][0]!=DAY:
            raise ValueError("Missing close")
        result.append((trend,vol,rows[index+24][4]/rows[index][4]-1))
    return result


def forecast(past, trend, vol):
    # The caller withholds the latest completed day as a one-day embargo.
    if len(past)<120:
        raise ValueError("Insufficient training data")
    output = {}
    for key,values in (("all",[r for _,_,r in past]),
                       ("trend-"+trend,[r for t,_,r in past if t==trend]),
                       ("vol-"+vol,[r for _,v,r in past if v==vol])):
        if len(values)<40:
            continue
        if any(not math.isfinite(r) or not -1<=r<=1 for r in values):
            raise ValueError("Invalid return")
        worst = sorted(-r for r in values)[-math.ceil(len(values)/20):]
        output[key] = dict(n=len(values),var=worst[0],cvar=statistics.mean(worst),
                           p_loss=sum(v<0 for v in values)/len(values))
    return output


def daily_scores(records):
    groups = {}
    for i in range(121,len(records)):
        trend,vol,move = records[i]
        pred = forecast(records[:i-1],trend,vol)
        baseline = (pred["all"]["p_loss"]-int(move<0))**2
        for key,p in pred.items():
            g = groups.setdefault(key,[])
            loss = -move
            hit = loss>p["var"]
            g.append((hit,(p["p_loss"]-int(move<0))**2,baseline,
                      p["var"],p["cvar"],loss,p["n"]))
    out = {}
    for key,values in groups.items():
        hits = [v for v in values if v[0]]
        out[key] = dict(n=len(values),breaches=len(hits),rate=len(hits)/len(values),
                        brier=statistics.mean(v[1] for v in values),
                        matched_baseline=statistics.mean(v[2] for v in values),
                        mean_var95=statistics.mean(v[3] for v in values),
                        mean_cvar95=statistics.mean(v[4] for v in values),
                        mean_breach_loss=statistics.mean(v[5] for v in hits) if hits else None,
                        min_training=min(v[6] for v in values))
    return out


def outcomes(changes):
    wealth = high = 1
    dd = 0
    low = 1
    for change in changes:
        wealth *= 1+change
        high = max(high,wealth)
        low = min(low,wealth)
        dd = max(dd,1-wealth/high)
    return dict(loss=1-wealth,drawdown=dd,ruin=low<=0.5)


def path_scores(records,paths=2000):
    """Thirty-day nonoverlapping outcomes. Match only first-block volatility."""
    result = []
    returns = [r for _,_,r in records]
    for i in range(141,len(records)-29,30):
        history = returns[:i-1]
        vol = records[i][1]
        actual = outcomes(returns[i:i+30])
        for block in (3,7,14):
            matches = [j for j in range(len(history)-block+1) if records[j][1]==vol]
            for method,starts in (("all",None),("vol-"+vol,matches)):
                if starts is not None and len(starts)<20:
                    continue
                est = block_risk(history,block=block,paths=paths,first_starts=starts)
                result.append(dict(index=i,method=method,actual=actual,estimate=est,
                                   breached=actual["loss"]>est["var95"],
                                   dd_error=(int(actual["drawdown"]>=0.05)-est["drawdown_over_5pct"])**2,
                                   ruin_error=(int(actual["ruin"])-est["ruin_probability"])**2))
    return result


def run(history):
    store = history.storage
    store.admit()
    data = [read(history,p,0,260,MODEL_START) for p in PAIRS]
    report = dict(input=digest(data),assets={},execution=False)
    for i,p in enumerate(PAIRS):
        records = samples(data[i],data[1-i])
        report["assets"][p] = dict(daily=daily_scores(records),monthly=path_scores(records))
    folder = store.root/"reports"
    folder.mkdir(exist_ok=True)
    publish(folder/"risk-development.json",json.dumps(report,allow_nan=False).encode())
    return {p:dict(daily=v["daily"]["all"],groups=len(v["daily"]),monthly=len(v["monthly"]))
            for p,v in report["assets"].items()}
