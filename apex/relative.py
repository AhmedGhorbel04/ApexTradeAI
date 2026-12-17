"""Read-only pair analysis. No borrowing, portfolio target or promotion."""
import json
import math
import statistics


from .archive import MODEL_START, digest, read
from .market import PAIRS
from .storage import publish


def spreads(x,y,split):
    if len(x)!=len(y) or not 100 <= split < len(x):
        raise ValueError("Bad split")
    slope,offset = statistics.linear_regression(x[:split],y[:split])
    residual = [b-slope*a-offset for a,b in zip(x,y)]
    sd = statistics.stdev(residual[:split])
    if sd <= 1e-10:
        raise ValueError("Degenerate spread")
    center = statistics.mean(residual[:split])
    return [(v-center)/sd for v in residual], slope


def diagnose(history):
    storage = history.storage
    storage.admit()
    series = [read(history,p,0,180,MODEL_START) for p in PAIRS]
    first,second = series
    if any(a[0]!=b[0] for a,b in zip(first,second)):
        raise ValueError("Misaligned pairs")
    x,y = [[math.log(r[4]) for r in series[n]] for n in (0,1)]
    boundary = 120*24
    z,beta = spreads(x,y,boundary)
    opportunities = []
    for t in range(boundary+24,len(z)-7,7):
        if abs(z[t])>=2:
            opportunities.append(abs(z[t+6])<abs(z[t]))
    thresholds = {}
    for p,rows in zip(PAIRS,series):
        moves = [rows[j+24][4]/rows[j][4]-1 for j in range(boundary,len(rows)-24,24)]
        thresholds[p] = {str(h):sum(m>=h for m in moves) for h in (0.03,0.05,0.10)}
    result = dict(dataset=digest(series), beta=beta, extreme_samples=len(opportunities),
                  contractions=sum(opportunities), daily_asset_moves=thresholds,
                  cointegration_established=False,trade_allowed=False)
    folder = storage.root / "reports"
    folder.mkdir(exist_ok=True)
    publish(folder / "relative.json",json.dumps(result).encode())
    return result
