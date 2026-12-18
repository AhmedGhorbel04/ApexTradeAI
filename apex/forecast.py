"""Prospective research forecasts only. No optimizer, order or registry access."""
import json
import math
import time

from .archive import HOUR, digest
from .continuity import valid_path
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
    state = json.loads(valid_path(folder/"state.json").read_text())
    if "status" in state:
        from .learning import checkpoint_state
        state,_ = checkpoint_state(folder,t//DAY)
    version = state["last"]
    if (type(version) is not int or state["day"]!=t//DAY or not 0<=state["day"]-version<14):
        return None
    model = json.loads(valid_path(folder/f"model-{version}.json").read_text())
    if (digest(model)!=state["hash"] or model["day"]!=version or model["promotion"] is not False):
        raise ValueError("Changed training checkpoint")
    series = [[candle(r) for r in history.bars(p,t-49*HOUR,t,60)] for p in PAIRS]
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


def verify_window(record):
    if (record["research_only"] is not True or set(record["pairs"])!=set(PAIRS)
            or any(type(record[k]) is not int for k in ("t","observed","begin","end"))
            or record["t"]%PERIOD or not record["t"]<=record["observed"]<record["t"]+WINDOW
            or record["begin"]!=(record["observed"]//MINUTE+1)*MINUTE
            or record["end"]!=record["begin"]+6*HOUR):
        raise ValueError("Invalid target window")


def settle(history,record,cutoff):
    verify_window(record)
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
    dest = valid_path(folder/"forecasts")
    dest.mkdir(exist_ok=True)
    now = int(clock()*1000)
    t = now//PERIOD*PERIOD
    if not 0<=now-cutoff<=90000:
        return dict(status="stale")
    # Install an empty head before first publication. After a crash a new file
    # may precede its index entry, but an indexed receipt may never disappear.
    index = valid_path(folder/"forecast-index.json")
    if not index.exists():
        if any(dest.glob("*.json")):
            raise ValueError("Missing forecast index")
        save(index,dict(t=t,files={}))
    prior = read(index)
    if type(prior["t"]) is not int or prior["t"]>t or prior["t"]%PERIOD:
        raise ValueError("Forecast clock regression")
    files = {}
    def check(path,item):
        stamp = digest(item)
        if prior["files"].get(path.name,stamp)!=stamp:
            raise ValueError("Conflicting forecast evidence")
        files[path.name] = stamp
    summary = dict(status="waiting",recent_scored=0)
    completed = {pair:[] for pair in PAIRS}
    # Revisit a bounded 30-day history. Missing windows cannot gain forecasts later.
    for key in range(t-30*DAY+PERIOD,t+PERIOD,PERIOD):
        path = valid_path(dest/f"{key}.json")
        result = valid_path(dest/f"{key}-score.json")
        if not path.exists():
            if path.name in prior["files"] or result.exists() or result.name in prior["files"]:
                raise ValueError("Missing published forecast")
            continue
        record = read(path)
        check(path,record)
        verify_window(record)
        if record["t"]!=key or record["observed"]>now:
            raise ValueError("Forecast timestamp mismatch")
        if key==t:
            summary.update(status="recorded",latest=record)
        if result.exists():
            actual = read(result)
            if actual["forecast"]!=digest(record) or record["end"]>cutoff:
                raise ValueError("Invalid settlement")
        else:
            if result.name in prior["files"]:
                raise ValueError("Missing published settlement")
            actual = settle(history,record,cutoff)
            if actual is None:
                continue
            actual["settled_ms"] = int(clock()*1000)
            if actual["settled_ms"]<record["end"]:
                raise ValueError("Unsettled result")
            save(result,actual)
        check(result,actual)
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
            check(path,new)
            summary.update(status="recorded",latest=new)
    summary["competition"] = {p:board(rows) for p,rows in completed.items()}
    head = dict(t=t,files=files)
    if head!=prior:
        save(index,head)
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
