"""Forward-only multi-timeframe diagnostics. No execution or model registration."""
import json
import time

from .features import features
from .history import History
from .market import DAY, MINUTE, PAIRS, candle
from .universe import read_point, write_point

FRAMES = (1,5,15)
HORIZON = 60*MINUTE
HURDLE = 0.0034


def signal(rows, peer, minutes, cutoff):
    delta = minutes*MINUTE
    end = cutoff//delta*delta
    if (minutes not in FRAMES or len(rows)!=49 or len(peer)!=49
            or rows[-1][0]!=end-delta):
        raise ValueError("Incomplete frame")
    rows = [candle(r) for r in rows]
    peer = [candle(r) for r in peer]
    x,regime,vol = features(rows,peer,48,delta)
    previous = rows[-7][4]/rows[-13][4]-1
    acceleration = x[1]-previous
    direction = 0
    if regime not in ("abnormal","thin","uncertain"):
        for sign in (1,-1):
            if (min(sign*x[j] for j in (1,3,4))>0 and
                    (sign*acceleration>0 or x[11]==sign) and x[8]>=0.8):
                direction = sign
    return dict(end=end,direction=direction,regime=regime,volatility=vol,
                acceleration=acceleration,volume_ratio=x[8],relative=x[13],breakout=x[11])


def project(history, cutoff):
    if type(cutoff) is not int or cutoff%MINUTE:
        raise ValueError("Bad minute")
    details = {p:{} for p in PAIRS}
    for minutes in FRAMES:
        delta = minutes*MINUTE
        end = cutoff//delta*delta
        data = [history.bars(p,end-49*delta,end,minutes) for p in PAIRS]
        for i,p in enumerate(PAIRS):
            details[p][str(minutes)] = signal(data[i],data[1-i],minutes,cutoff)
    result = {}
    for p,frames in details.items():
        votes = sum(f["direction"] for f in frames.values())
        safe = all(f["regime"] not in ("abnormal","thin","uncertain") for f in frames.values())
        direction = int(votes>=2)-int(votes<=-2) if safe else 0
        result[p] = dict(frames=frames,consensus=direction)
    return result


def score(points, prices, at):
    """One nonoverlapping outcome per hour at most. Ignore still-open labels."""
    totals = {key:dict(alerts=0,false=0,negative_labels=0,false_positive=0)
              for key in ("1","5","15","consensus")}
    next_allowed = eligible = missing = 0
    for point in sorted(points,key=lambda p:p["observed_ms"]):
        observed = point["observed_ms"]
        begin = (observed//MINUTE+1)*MINUTE
        end = begin+HORIZON
        if end>at or begin<next_allowed:
            continue
        if not 0<=observed-point["cutoff"]<=90_000:
            raise ValueError("Stale signal")
        next_allowed = end
        window = [prices.get(t) for t in range(begin,end,MINUTE)]
        if None in window:
            missing += 1
            continue
        eligible += 1
        move = window[-1][4]/window[0][1]-1
        for name,stats in totals.items():
            vote = point["consensus"] if name=="consensus" else point["frames"][name]["direction"]
            if vote not in (-1,0,1):
                raise ValueError("Invalid vote")
            # Directional errors include down calls. False positive rate is long-only.
            stats["alerts"] += vote!=0
            stats["false"] += vote!=0 and vote*move<=HURDLE
            stats["negative_labels"] += move<=HURDLE
            stats["false_positive"] += vote==1 and move<=HURDLE
    for v in totals.values():
        v["false_discovery_rate"] = v["false"]/v["alerts"] if v["alerts"] else None
        v["false_positive_rate"] = v["false_positive"]/v["negative_labels"] if v["negative_labels"] else None
    return dict(settled=eligible,missing=missing,methods=totals)


def recent(history,at):
    start = (at//DAY-2)*DAY
    points = []
    for day in range(start//DAY,at//DAY+1):
        path = history.storage.data/"trend-history"/f"day-{day}.parquet"
        if path.is_symlink():
            raise ValueError("Linked history")
        if path.exists():
            for t,raw in history.db.execute("SELECT t,payload FROM read_parquet(?) WHERE t BETWEEN ? AND ?",
                                             [str(path),start,at]).fetchall():
                item = json.loads(raw)
                if item["observed_ms"]!=t:
                    raise ValueError("Mismatched time")
                points.append(item)
    report = {}
    for p in PAIRS:
        bars = history.bars(p,start//MINUTE*MINUTE,at//MINUTE*MINUTE)
        prices = {r[0]:candle(r) for r in bars}
        ordered = [dict(observed_ms=r["observed_ms"],cutoff=r["cutoff"],**r["pairs"][p]) for r in points]
        report[p] = score(ordered,prices,at)
    return report


def monitor(storage,clock=time.time):
    path = storage.data/"status.json"
    if not path.exists():
        return None
    status = json.loads(path.read_text())
    now = int(clock()*1000)
    cutoff = status.get("cutoff_ms")
    if status.get("complete") is not True or type(cutoff) is not int or not 0<=now-cutoff<=90000:
        return None
    history = History(storage)
    try:
        last = read_point(history,now,15*MINUTE,"trend-history")
        if last and last["cutoff"]>cutoff:
            raise ValueError("Regressed market")
        if not last or last["cutoff"]!=cutoff:
            signals = project(history,cutoff)
            observed = int(clock()*1000)
            if not now<=observed<=cutoff+90000:
                return None
            last = dict(observed_ms=observed,cutoff=cutoff,pairs=signals)
            write_point(storage,last,"trend-history")
        return dict(latest=last,recent=recent(history,cutoff))
    finally:
        history.db.close()
