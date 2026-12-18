"""Retrospective asset excursion counts. Never select trades using future highs."""
import json
import statistics

from .archive import MODEL_START, digest, read
from .history import History
from .market import PAIRS
from .replay import simulate
from .storage import Storage, configure, publish
from .study import metrics


def episode(pair,rows,day,stress=1):
    start = day*24
    end = start+24
    if day<2 or end>len(rows):
        raise ValueError("Incomplete day")
    # Fixed, prescheduled target, including the extra execution bar.
    targets = {j:True for j in range(start-2,end-5)}
    sim = simulate(pair,rows,"episode",start,end,stress,targets=targets)
    stats,_ = metrics(sim,rows,start,end,stress)
    basis = sum(q*p+fee for _,q,p,fee in sim["fills"] if q>0)
    closed = basis>0 and not sim["open_units"]
    return dict(day=day,high_move=max(r[2] for r in rows[start:end])/rows[start][1]-1,
                close_move=stats["passive_price_change"],net_marked=stats["net"],
                realized=stats["realized_pnl"],unresolved=bool(sim["open_units"]),
                deployed_return=stats["realized_pnl"]/basis if closed else None)


def counts(samples):
    summary = {}
    for level in (3,5,10):
        threshold = level/100
        summary[str(level)] = dict(
            asset_high=sum(r["high_move"]>=threshold for r in samples),
            asset_close=sum(r["close_move"]>=threshold for r in samples),
            deployed=sum(r["deployed_return"] is not None and r["deployed_return"]>=threshold for r in samples),
            account=sum(r["net_marked"]>=threshold for r in samples))
    return dict(days=len(samples),thresholds=summary,
                mean_marked=statistics.mean(r["net_marked"] for r in samples),
                mean_realized_usdt=statistics.mean(r["realized"] for r in samples),
                unresolved=sum(r["unresolved"] for r in samples),
                closed=sum(r["deployed_return"] is not None for r in samples))


def run(history):
    storage = history.storage
    storage.admit()
    data = [read(history,p,0,260,MODEL_START) for p in PAIRS]
    report = dict(inputs=digest(data),execution=False,episodes={},summary={})
    for p,rows in zip(PAIRS,data,strict=True):
        for label,cost in (("base",1),("stress",2)):
            entries = [episode(p,rows,n,cost) for n in range(2,260)]
            report["episodes"][p+label] = entries
            report["summary"][p+label] = counts(entries)
    path = storage.root/"reports/moves-E.json"
    path.parent.mkdir(exist_ok=True,parents=True)
    if path.exists():
        if digest(json.loads(path.read_text()))!=digest(report):
            raise ValueError("Changed excursion report")
    else:
        publish(path,json.dumps(report,allow_nan=False).encode())
    return report["summary"]


if __name__=="__main__":
    configure()
    storage = Storage()
    with storage.lock("allocation"):
        h = History(storage)
        try:
            print(json.dumps(run(h)))
        finally:
            h.db.close()
