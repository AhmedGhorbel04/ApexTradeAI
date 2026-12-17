"""Causal hourly features at a closed-bar index. Labels live outside this module."""
import json
import math
from collections import Counter

from .archive import HOUR, MODEL_START, read
from .market import PAIRS
from .storage import publish

NAMES = ("one", "six", "day", "ma_gap", "ema_gap", "rsi", "vol", "expansion",
         "volume_ratio", "atr", "vwap_gap", "breakout", "correlation", "relative", "efficiency")


def mean(x):
    return math.fsum(x)/len(x)


def sd(x):
    avg = mean(x)
    return math.sqrt(mean([(v-avg)**2 for v in x]))


def features(rows, other, i, interval=HOUR):
    if i < 48 or i >= min(len(rows), len(other)):
        raise ValueError("Need 49 closed hours")
    w, b = rows[i-48:i+1], other[i-48:i+1]
    if any(x[0] != y[0] or x[0] != w[0][0] + k*interval for k, (x,y) in enumerate(zip(w,b))):
        raise ValueError("Misaligned series")
    price = w[-1][4]
    changes, peer = [[v[4]/u[4]-1 for u,v in zip(z,z[1:])] for z in (w,b)]
    vol = sd(changes[-24:])
    previous = sd(changes[:24])
    cov = mean([x*y for x,y in zip(changes,peer)])-mean(changes)*mean(peer)
    correlation = max(-1, min(1, cov/max(1e-12, sd(changes)*sd(peer))))
    recent = w[-24:]
    ema = w[0][4]
    for row in w[1:]:
        ema += (row[4]-ema) * 2/13
    weight = sum(x[5] for x in recent)
    vwap = sum(x[4]*x[5] for x in recent)/weight if weight else price
    atr = mean([max(y[2], x[4])-min(y[3], x[4]) for x,y in zip(w[-25:-1],recent)])/price
    high = max(r[2] for r in w[-25:-1])
    low = min(r[3] for r in w[-25:-1])
    day = price/w[-25][4]-1
    six = price/w[-7][4]-1
    ratio = w[-1][5]/max(1e-12, mean([r[5] for r in w[-25:-1]]))
    expansion = vol/max(0.000001, previous)
    efficiency = abs(sum(changes[-24:]))/max(1e-12, sum(map(abs, changes[-24:])))
    rsi = sum(max(0, r) for r in changes[-14:])/max(1e-12, sum(map(abs, changes[-14:])))
    breakout = int(price > high)-int(price < low)
    vals = (changes[-1], six, day, price/mean([x[4] for x in recent])-1, price/ema-1,
            rsi, vol, expansion, ratio, atr, price/vwap-1, breakout, correlation,
            day-(b[-1][4]/b[-25][4]-1), efficiency)
    if not all(map(math.isfinite, vals)):
        raise ValueError("Invalid feature")
    if w[-1][5]*price < 10000 or ratio < 0.05:
        regime = "thin"
    elif abs(changes[-1]) > max(0.05, 6*previous):
        regime = "abnormal"
    elif vol < 1e-6:
        regime = "uncertain"
    elif breakout:
        regime = "breakout" if breakout > 0 else "breakdown"
    elif efficiency > 0.3 and day*six > 0:
        regime = "bull" if day > 0 else "bear"
    elif efficiency < 0.1 and six*day < 0:
        regime = "reversion_candidate"
    else:
        regime = "sideways"
    return vals, regime, ("high" if expansion > 1.5 else "low" if expansion < 0.67 else "normal")


def diagnostics(history):
    rows = [read(history, p, 0, 180, MODEL_START) for p in PAIRS]
    result = {}
    for n,p in enumerate(PAIRS):
        regimes, volatility = Counter(), Counter()
        counts = {k:[0,0,0] for k in ("full", "without_volume", "without_trend", "without_relative")}
        for i in range(48, len(rows[n])-6):
            v, label, zone = features(rows[n], rows[1-n], i)
            regimes[label] += 1
            volatility[zone] += 1
            outcome = rows[n][i+6][4]/rows[n][i][4]-1 > 0.0034
            rules = dict(volume=v[8] > 1, trend=v[1] > 0 and v[2] > 0, relative=v[13] >= 0)
            for key, stats in counts.items():
                alert = label not in ("thin","abnormal","uncertain") and all(
                    passed for name,passed in rules.items() if key != "without_"+name)
                stats[0] += alert
                stats[1] += alert and not outcome
                stats[2] += not outcome
        result[p] = dict(regimes=regimes, volatility=volatility, screens={
            k:dict(alerts=a, false_positives=b, false_positive_rate=b/c if c else None,
                   false_discovery_rate=b/a if a else None) for k,(a,b,c) in counts.items()})
    path = history.storage.root / "reports" / "features-B.json"
    path.parent.mkdir(exist_ok=True)
    publish(path, json.dumps(result, allow_nan=False).encode())
    return result
