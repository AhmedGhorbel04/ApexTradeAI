"""L1. Exercise the prospective scorekeeper on historical development data only."""
import json
import random

from .archive import HOUR, MODEL_START, digest, read
from .features import features
from .forecast import estimate, read as receipt, save
from .history import History
from .learning import train
from .league import board, deterioration, ticket, result
from .market import PAIRS
from .shifts import compare
from .storage import Storage, configure


def simulate_shifts():
    rng = random.Random(42)
    counts = dict(stationary_vol=0,stationary_corr=0,vol=0,corr=0,loss=0,stationary_loss=0)
    for _ in range(500):
        x = [rng.gauss(0,1) for _ in range(240)]
        y = [0.8*v+0.6*rng.gauss(0,1) for v in x]
        stable = compare(x,y)
        changed = compare(x[:180]+[3*v for v in x[180:]],y[:180]+[-v for v in y[180:]])
        counts["stationary_vol"] += bool(stable["changed"])
        counts["stationary_corr"] += stable["decoupling"]
        counts["vol"] += bool(changed["changed"])
        counts["corr"] += changed["decoupling"]
        errors = [max(0,min(1,rng.gauss(0.25,0.12))) for _ in range(90)]
        counts["stationary_loss"] += deterioration(errors)
        counts["loss"] += deterioration(errors[:75]+[0.55]*15)
    return counts


def rehearse(store,rows,peer,index,folder,source):
    outcomes = []
    for day in range(30,260,14):
        store.admit()
        path = folder/f"{index}-{day}.json"
        if not path.exists():
            split = slice((day-30)*24,day*24)
            model = train(rows[split],peer[split])
            key = digest(model)
            new = []
            for hour in range(day*24,min(day+14,260)*24,8):
                start = rows[hour][0]
                values,regime,_ = features(rows,peer,hour-1)
                p = dict(regime=regime,**estimate(model,values))
                p["league"] = ticket(p,(outcomes+new)[-89:],start)
                move = rows[hour+5][4]/rows[hour][1]-1
                new.append(result(p,key,start,start+6*HOUR,start+6*HOUR,move))
            save(path,dict(day=day,index=index,source=source,prior=digest(outcomes),results=new))
        item = receipt(path)
        if (item["day"]!=day or item["index"]!=index or item["source"]!=source
                or item["prior"]!=digest(outcomes)):
            raise ValueError("Changed rehearsal sequence")
        outcomes.extend(item["results"])
    if len(outcomes)!=690:
        raise ValueError("Incomplete outcomes")
    return board(outcomes)


def run(h):
    store = h.storage
    store.admit()
    data = [read(h,p,0,260,MODEL_START) for p in PAIRS]
    source = digest(data)
    folder = store.root/"reports/L1"
    folder.mkdir(exist_ok=True)
    final = folder/"report.json"
    if final.exists() and any(not (folder/f"{i}-{d}.json").exists()
                              for i in range(2) for d in range(30,260,14)):
        raise ValueError("Missing sealed block")
    scores = {p:rehearse(store,data[i],data[1-i],i,folder,source) for i,p in enumerate(PAIRS)}
    report = dict(source=source,scores=scores,shifts=simulate_shifts(),approved=False)
    if not final.exists():
        save(final,report)
    if receipt(final)!=report:
        raise ValueError("Changed rehearsal")
    return dict(shifts=report["shifts"],brier={k:v["brier"] for k,v in scores.items()})


if __name__=="__main__":
    configure()
    store = Storage()
    with store.lock("allocation"):
        h = History(store)
        try:
            print(json.dumps(run(h),allow_nan=False))
        finally:
            h.db.close()
