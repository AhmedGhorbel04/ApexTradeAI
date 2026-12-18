"""Prospective research forecasts only. No optimizer, order or registry access."""
import json
import math
import time

from .archive import HOUR, digest
from .features import features
from .history import History
from .league import board, record as record_result, ticket
from .market import DAY, MINUTE, PAIRS, candle
from .storage import publish

PERIOD = 8*HOUR
WINDOW = 10*MINUTE


def estimate(model,x):
    z = [(a-b)/s for a,b,s in zip(x,model["center"],model["scale"],strict=True) if s>0]
    if len(z)!=len(x) or not all(math.isfinite(v) for v in z):
        raise ValueError("Invalid standardization")

    def linear(weights,bias):
        value = math.fsum(a*b for a,b in zip(z,weights,strict=True))+bias
        if not math.isfinite(value):
            raise ValueError("Invalid forecast")
        return value

    p = 1/(1+math.exp(-max(-40,min(40,linear(model["coef"],model["intercept"])))))
    mean,down,vol = [linear(w,b) for w,b in zip(model["ridge"],model["offset"],strict=True)]
    base = model["prevalence"][0]
    if not 0<=base<=1:
        raise ValueError("Invalid prevalence")
    entropy = -sum(v*math.log2(v) for v in (p,1-p) if v)
    return dict(p_up=p,entropy=entropy,base=base,mean=mean,downside=min(0,down),volatility=max(0,vol))


def issue(history,folder,t,clock):
    state = json.loads((folder/"state.json").read_text())
    version = state["last"]
    if (type(version) is not int or state["day"]!=t//DAY or not 0<=state["day"]-version<14):
        return None
    model = json.loads((folder/f"model-{version}.json").read_text())
    if (digest(model)!=state["hash"] or model["day"]!=version or model["promotion"] is not False):
        raise ValueError("Changed training checkpoint")
    series = [history.bars(p,t-49*HOUR,t,60) for p in PAIRS]
    if any(len(r)!=49 or r[-1][0]!=t-HOUR for r in series):
        raise ValueError("Missing forecast history")
    values = {}
    for i,p in enumerate(PAIRS):
        x,regime,vol = features(series[i],series[1-i],48)
        values[p] = dict(regime=regime,band=vol,**estimate(model["models"][p],x))
    observed = int(clock()*1000)
    if not t<=observed<t+WINDOW:
        return None
    begin = (observed//MINUTE+1)*MINUTE
    return dict(t=t,observed=observed,model=state["hash"],inputs=digest(series),pairs=values,
                begin=begin,end=begin+6*HOUR,research_only=True)


def settle(history,record,cutoff):
    if (record["t"]%PERIOD or not record["t"]<=record["observed"]<record["t"]+WINDOW
            or record["begin"]!=(record["observed"]//MINUTE+1)*MINUTE
            or record["end"]!=record["begin"]+6*HOUR):
        raise ValueError("Invalid target window")
    if cutoff<record["end"]:
        return None
    scores = {}
    for pair in PAIRS:
        rows = history.bars(pair,record["begin"],record["end"])
        if len(rows)!=360 or any(r[0]!=record["begin"]+i*MINUTE for i,r in enumerate(rows)):
            return None
        rows = [candle(r) for r in rows]
        steps = [rows[0][1]]+[r[4] for r in rows[59::60]]
        move = steps[-1]/steps[0]-1
        realized = math.sqrt(sum((b/a-1)**2 for a,b in zip(steps,steps[1:])))
        p = record["pairs"][pair]
        scores[pair] = dict(move=move,brier=(p["p_up"]-int(move>0))**2,
                            baseline=(p["base"]-int(move>0))**2,absolute_error=abs(move-p["mean"]),
                            downside_error=abs(min(0,move)-p["downside"]),
                            volatility_error=abs(realized-p["volatility"]),outcomes=digest(rows))
    return dict(forecast=digest(record),scores=scores)


def save(path,data):
    publish(path,json.dumps(dict(data=data,sha256=digest(data)),allow_nan=False).encode())


def read(path):
    wrapper = json.loads(path.read_text())
    if digest(wrapper["data"])!=wrapper["sha256"]:
        raise ValueError("Changed forecast record")
    return wrapper["data"]


def update(history,folder,cutoff,clock):
    dest = folder/"forecasts"
    dest.mkdir(exist_ok=True)
    now = int(clock()*1000)
    t = now//PERIOD*PERIOD
    if not 0<=now-cutoff<=90000:
        return dict(status="stale")
    summary = dict(status="waiting",recent_scored=0)
    completed = {pair:[] for pair in PAIRS}
    # Revisit a bounded 30-day history. Missing windows cannot gain forecasts later.
    for key in range(t-30*DAY+PERIOD,t+PERIOD,PERIOD):
        path = dest/f"{key}.json"
        if not path.exists():
            continue
        record = read(path)
        if record["t"]!=key or record["observed"]>now:
            raise ValueError("Forecast timestamp mismatch")
        if key==t:
            summary.update(status="recorded",latest=record)
        result = dest/f"{key}-score.json"
        if result.exists():
            actual = read(result)
            if actual["forecast"]!=digest(record) or record["end"]>cutoff:
                raise ValueError("Invalid settlement")
        else:
            actual = settle(history,record,cutoff)
            if actual is None:
                continue
            actual["settled_ms"] = int(clock()*1000)
            if actual["settled_ms"]<record["end"]:
                raise ValueError("Unsettled result")
            save(result,actual)
        record_result(completed,record,actual,int(clock()*1000))
        summary["recent_scored"] += 1
        summary["last_score"] = actual["scores"]
    path = dest/f"{t}.json"
    if not path.exists() and cutoff>=t and now-t<WINDOW:
        new = issue(history,folder,t,clock)
        if new:
            for pair,p in new["pairs"].items():
                p["league"] = ticket(p,completed[pair],new["observed"])
            save(path,new)
            summary.update(status="recorded",latest=new)
    summary["competition"] = {p:board(rows) for p,rows in completed.items()}
    return summary


def monitor(storage,clock=time.time):
    folder = storage.root/"reports"/"monitor"
    if not (folder/"state.json").exists():
        return dict(status="collecting")
    status = json.loads((storage.data/"status.json").read_text())
    if status.get("complete") is not True:
        return dict(status="incomplete")
    history = History(storage)
    try:
        return update(history,folder,status["cutoff_ms"],clock)
    finally:
        history.db.close()
