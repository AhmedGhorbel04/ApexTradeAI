"""Scheduled CPU research only. No path from retraining to the risk allowlist."""
import json
import math
import random

from .archive import HOUR, MODEL_START, digest, read
from .market import DAY, PAIRS, candle
from .storage import publish


def alarm(errors):
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in errors):
        raise ValueError("Invalid loss")
    return len(errors)>=96 and sum(errors[-24:])/24 - sum(errors[-96:-24])/72 > 0.12


def detector_check():
    rng = random.Random(42)
    steady = [min(1,max(0,rng.gauss(0.24,0.10))) for _ in range(1000)]
    trace = steady + [0.60]*24
    rate = sum(alarm(steady[i-96:i]) for i in range(96,1001))/905
    delay = next((i for i in range(1,25) if alarm(trace[904+i:1000+i])), None)
    return dict(stationary_false_alarm=rate, shift_delay=delay)


def due(last, day, drift):
    return last is None or day-last >= (3 if drift else 14)


def train(rows, peer):
    from .models import fit, labels, matrix, predict, score
    end = len(rows)
    cutoff = end-48
    x, _ = matrix(rows, peer, 48, cutoff-6)
    models = fit(x, labels(rows, 48, cutoff))
    val, _ = matrix(rows, peer, end-24, end-6)
    truth = labels(rows, end-24, end)
    logit = models["logistic"]
    ridge = models["ridge"]
    return dict(scores={k:score(v,truth) for k,v in predict(models,val).items()},
                ridge=ridge[-1].coef_.tolist(),offset=ridge[-1].intercept_.tolist(),
                prevalence=models["prevalence"].tolist(),
                intercept=float(logit[-1].intercept_[0]), coef=logit[-1].coef_[0].tolist(),
                center=logit[0].mean_.tolist(), scale=logit[0].scale_.tolist())


def settled(rows, peer, model):
    import numpy as np
    from .models import labels, matrix
    n = len(rows)
    x, _ = matrix(rows, peer, n-30, n-6)
    y = labels(rows, n-30, n)[:,0]
    z = ((x-model["center"])/model["scale"]) @ model["coef"] + model["intercept"]
    return ((1/(1+np.exp(-np.clip(z,-40,40)))-y)**2).tolist()


def advance(storage, folder, day, rows, *, origin=0):
    storage.admit()
    start = origin+(day-30)*DAY
    if (len(rows)!=len(PAIRS) or any(len(r)!=720 for r in rows)
            or any(candle(bar)[0]!=start+i*HOUR for series in rows for i,bar in enumerate(series))):
        raise ValueError("Need 30 contiguous days")
    folder.mkdir(exist_ok=True, parents=True)
    checkpoint = folder / "state.json"
    state = json.loads(checkpoint.read_text()) if checkpoint.exists() else dict(
        day=-1, last=None, errors={p:[] for p in PAIRS})
    if day <= state["day"]:
        return state["status"]
    alarms = {}
    if state["last"] is not None:
        artifact = json.loads((folder / f"model-{state['last']}.json").read_text())
        if digest(artifact) != state["hash"]:
            raise ValueError("Changed checkpoint")
        for i,p in enumerate(PAIRS):
            errors = state["errors"][p] if day == state["day"]+1 else []
            if day-state["last"] >= 2:
                errors.extend(settled(rows[i], rows[1-i], artifact["models"][p]))
            state["errors"][p] = errors[-96:]
            alarms[p] = alarm(state["errors"][p])
    retrain = due(state["last"],day,any(alarms.values()))
    if retrain:
        artifact = dict(input=digest(rows), day=day, promotion=False,
                        models={p:train(rows[i],rows[1-i]) for i,p in enumerate(PAIRS)})
        publish(folder / f"model-{day}.json", json.dumps(artifact, allow_nan=False).encode())
        state.update(last=day, hash=digest(artifact), errors={p:[] for p in PAIRS})
    state.update(day=day, status=dict(day=day, alarms=alarms, retrained=retrain, active="cash"))
    publish(folder / f"review-{day}.json", json.dumps(state["status"]).encode())
    publish(checkpoint, json.dumps(state, allow_nan=False).encode())
    return state["status"]


def scheduled(history, cutoff):
    storage = history.storage
    day = cutoff//DAY
    anchor = storage.data / "monitor-start.json"
    if not anchor.exists():
        publish(anchor, json.dumps(day+1).encode())
    start = json.loads(anchor.read_text())
    if day-start < 30:
        return dict(status="collecting", full_days=max(0, day-start), required=30)
    folder = storage.root / "reports" / "monitor"
    checkpoint = folder / "state.json"
    if checkpoint.exists() and (state := json.loads(checkpoint.read_text()))["day"] >= day:
        return state["status"]
    rows = [history.bars(p,(day-30)*DAY,day*DAY,60) for p in PAIRS]
    return advance(storage,folder,day,rows)


def rehearsal(history):
    folder = history.storage.root / "reports" / "monitor-rehearsal"
    days = []
    for day in range(30,46):
        file = folder / f"review-{day}.json"
        if file.exists() and (folder / "state.json").exists() and json.loads(
                (folder / "state.json").read_text())["day"] >= day:
            days.append(json.loads(file.read_text()))
            continue
        rows = [read(history,p,day-30,day,MODEL_START) for p in PAIRS]
        days.append(advance(history.storage,folder,day,rows,origin=MODEL_START))
    return dict(detector=detector_check(), reviews=len(days),
                training_days=[d["day"] for d in days if d["retrained"]])
