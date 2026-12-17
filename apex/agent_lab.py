"""One-step Monte Carlo control over isolated 12-hour episodes. No paper interface."""
import json
import math
import random

from .archive import MODEL_START, digest, read
from .features import features
from .market import PAIRS
from .replay import simulate
from .storage import publish
from .study import metrics


def reward(summary):
    return (summary["net"] - 1.5*summary["drawdown"] - 0.001*summary["turnover"]
            - 0.0002*summary["exposure"] - 0.01*summary["unresolved"])


def episode(pair, rows, t, action, stress=1):
    if type(action) is not bool or t<48 or t+14>len(rows):
        raise ValueError("Invalid episode")
    first, end = t+2,t+14
    targets = {i:action for i in range(t,t+10)}
    sim = simulate(pair,rows,"episode",first,end,stress,targets=targets)
    summary, _ = metrics(sim,rows,first,end,stress)
    summary["unresolved"] = int(sim["open_units"] > 0)
    return summary


def state(rows,peer,t):
    _,regime,vol = features(rows,peer,t)
    return regime+"-"+vol


def learn(pair,rows,peer,stop):
    q = {}
    rng = random.Random(42)
    for t in range(48,stop-13,14):
        key = state(rows,peer,t)
        values = q.setdefault(key,[0.0,0])
        explore = rng.random() < 0.25
        take = bool(explore or not values[1] or values[0] > 0)
        if take:
            r = reward(episode(pair,rows,t,True))
            values[1] += 1
            values[0] += (r-values[0])/values[1]
    return q


def experiment(history):
    storage = history.storage
    storage.admit()
    path = storage.root / "reports/episodes-v1.json"
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        return json.loads(path.read_text())["results"]
    series = [read(history,p,0,180,MODEL_START) for p in PAIRS]
    results, tables = {}, {}
    for i,pair in enumerate(PAIRS):
        rows,peer = series[i],series[1-i]
        policy = tables[pair] = learn(pair,rows,peer,120*24)
        returns = {name:[] for name in ("cash","long","agent","stressed")}
        unresolved = dict.fromkeys(returns,0)
        for t in range(121*24,len(rows)-13,14):
            value,count = policy.get(state(rows,peer,t),(0,0))
            take = bool(value>0 and count>=5)
            for name, seq in returns.items():
                action = name=="long" or (name in ("agent","stressed") and take)
                outcome = episode(pair,rows,t,action,2 if name=="stressed" else 1)
                seq.append(outcome["net"])
                unresolved[name] += outcome["unresolved"]
        results[pair] = {name:math.fsum(seq)/len(seq) for name,seq in returns.items()}
        results[pair].update(episodes=len(returns["agent"]), unresolved=unresolved, approved=False)
    publish(path,json.dumps(dict(dataset=digest(series),policies=tables,results=results),
                            allow_nan=False).encode())
    return results
