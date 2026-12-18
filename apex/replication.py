"""R1. Reconstruct frozen E1 controls with an independent mark-to-market ledger."""
import json
import math
import statistics

from .archive import MODEL_START, digest, read
from .history import History
from .market import PAIRS, DAY
from .risk import Account, authorize
from .storage import Storage, configure

RULES = ("cash", "hold", "momentum", "sma")


def reconstruct(rows, pair, day, rule, cost):
    if rule not in RULES or cost not in (1,2):
        raise ValueError("Unknown control")
    first, end = 24*(day+1), 24*(day+50)
    if first<21 or end>len(rows):
        raise ValueError("Control window outside source")
    rate, impact = cost/1000, cost*7/10000
    capital = high = day_open = 10000.0
    units = entry = fees = traded = dd = 0.0
    last = count = 0
    prior_close = rows[first-1][4]
    for i in range(first,end):
        t, opening, top, bottom, close, available = rows[i]
        decision = i-2
        mark = rows[decision][4]
        signal = rule=="hold"
        if rule=="momentum":
            signal = mark>rows[decision-10][4]
        if rule=="sma":
            signal = mark>statistics.mean(r[4] for r in rows[decision-19:decision+1])
        if t//DAY != rows[i-1][0]//DAY:
            day_open = capital
        state = Account(capital-prior_close*units,units,high,day_open,entry,last)
        requested, _ = authorize(pair,state,t,mark,signal,4*cost,rows[decision][5])
        # P&L carried from the previous mark plus today's incremental fill P&L.
        capital += units*(close-prior_close)
        if requested and available>0:
            side = 1 if requested>0 else -1
            price = opening*(1+side*impact)
            delta = side*min(abs(requested),available/1000)
            fee = abs(delta)*price*rate
            if bottom<=price<=top and delta*price<=(state.cash-fee)/20:
                units += delta
                capital += delta*(close-price)-fee
                entry = price if side>0 else entry if units else 0.0
                last = t
                count += 1
                fees += fee
                traded += abs(delta)*price
        if units<0 or units*close>capital or not math.isfinite(capital):
            raise ValueError("Invalid capital")
        if i==end-1:
            capital -= units*close*(impact+rate-impact*rate)
        high = max(high,capital)
        dd = max(dd,(high-capital)/high)
        prior_close = close
    return dict(fills=count,unresolved=units>0,fees=fees,turnover=traded/10000,
                net=(capital-10000)/10000,drawdown=dd)


def discrepancy(actual,expected):
    if actual["fills"]!=expected["fills"] or actual["unresolved"]!=expected["unresolved"]:
        raise ValueError("Different trade history")
    errors = {k:abs(actual[k]-expected[k]) for k in ("fees","net","turnover","drawdown")}
    if any(not math.isfinite(x) or x>1e-9 for x in errors.values()):
        raise ValueError("Replication discrepancy")
    return errors


def check(history):
    path = history.storage.root/"reports/E1"
    doc = json.loads((path/"report.json").read_text())
    if digest(doc)!=json.loads((path/"receipt.json").read_text())["digest"]:
        raise ValueError("Changed study")
    series = [read(history,p,0,260,MODEL_START) for p in PAIRS]
    if digest(series)!=doc["summary"]["input"]:
        raise ValueError("Changed source")
    expected = {(p,d) for p in PAIRS for d in (110,160,210)}
    deviations = []
    for row in doc["folds"]:
        key = p,d = row["pair"],row["day"]
        if key not in expected:
            raise ValueError("Unexpected fold")
        expected.remove(key)
        for name in RULES:
            for mult, label in enumerate(("base","stress"),1):
                actual = reconstruct(series[PAIRS.index(p)],p,d,name,mult)
                deviations.append(discrepancy(actual,row["runs"][name][label]))
    if expected:
        raise ValueError("Missing fold")
    return dict(runs=len(deviations),maximum={k:max(v[k] for v in deviations)
                for k in deviations[0]},source=doc["summary"]["input"])


if __name__=="__main__":
    configure()
    h = History(Storage())
    try:
        print(json.dumps(check(h)))
    finally:
        h.db.close()
