"""Scheduled CPU research only. No path from retraining to the risk allowlist."""
import json
import math
import random

from .archive import HOUR, MODEL_START, digest, read
from .continuity import valid_path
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


def regression(rows,previous,current):
    """Flag degraded refits without dropping any forecasts from the live evaluation."""
    from .features import features
    from .forecast import estimate
    if (previous["day"]+3>current["day"] or len(rows)!=2 or
            any(len(r)!=720 for r in rows)):
        raise ValueError("No disjoint regression window")
    result = {}
    for i,pair in enumerate(PAIRS):
        sample = rows[i]
        losses = dict(previous=[],current=[],prevalence=[])
        for j in (696,702,708):
            x = features(sample,rows[1-i],j)[0]
            actual = int(sample[j+6][4]>sample[j][4])
            new = estimate(current["models"][pair],x)
            old = estimate(previous["models"][pair],x)
            for name,p in zip(losses,(old["p_up"],new["p_up"],new["base"]),strict=True):
                losses[name].append((actual-p)**2)
        scores = {k:math.fsum(v)/len(v) for k,v in losses.items()}
        result[pair] = dict(n=3,**scores,review=scores["current"]>=min(
            scores["previous"],scores["prevalence"]))
    return result


def checkpoint_state(folder, day):
    checkpoint = valid_path(folder/"state.json")
    if not checkpoint.exists():
        if (any(p.name!=f"model-{day}.json" for p in folder.glob("model-*.json"))
                or any(p.name!=f"review-{day}.json" for p in folder.glob("review-*.json"))):
            raise ValueError("Missing training checkpoint")
        return dict(day=-1,last=None,errors={p:[] for p in PAIRS}),None
    state = json.loads(checkpoint.read_text())
    version = state["last"]
    if (type(version) is not int or not 0<=version<=state["day"]<=day
            or state["status"]["active"]!="cash" or state["status"]["day"]!=state["day"]):
        raise ValueError("Inconsistent training clock or policy")
    model = valid_path(folder/f"model-{version}.json")
    artifact = json.loads(model.read_text())
    if (digest(artifact)!=state["hash"] or artifact["promotion"] is not False
            or artifact["day"]!=version or set(artifact["models"])!=set(PAIRS)):
        raise ValueError("Changed checkpoint")
    review = valid_path(folder/f"review-{state['day']}.json")
    if json.loads(review.read_text())!=state["status"]:
        raise ValueError("Changed daily review")
    if "state_hash" in state["status"] and state["status"]["state_hash"]!=digest(
            {k:v for k,v in state.items() if k!="status"}):
        raise ValueError("Changed daily state")
    return state,artifact


def fit_checkpoint(storage,folder,day,rows,parent):
    """A successful pair is never refitted after interruption of its sibling."""
    from .forecast import read as load, save
    stage = valid_path(folder/f"fit-{day}.json")
    dest = valid_path(folder/f"model-{day}.json")
    identity = dict(day=day,input=digest(rows),previous=parent)
    if stage.exists():
        work = load(stage)
        if work["identity"]!=identity:
            raise ValueError("Changed fit inputs")
    elif dest.exists() or (folder/f"review-{day}.json").exists():
        raise ValueError("Missing fit receipt")
    else:
        work = dict(identity=identity,models={},attempts={},failures=[])
    for i,pair in enumerate(PAIRS):
        if pair in work["models"]:
            continue
        if dest.exists() or work["attempts"].get(pair,0)>=2:
            raise ValueError("Review incomplete training")
        storage.admit()
        work["attempts"][pair] = work["attempts"].get(pair,0)+1
        save(stage,work)
        try:
            work["models"][pair] = train(rows[i],rows[1-i])
        except Exception as error:
            work["failures"].append(dict(pair=pair,reason=type(error).__name__))
            save(stage,work)
            raise
        save(stage,work)
    artifact = dict(input=identity["input"],day=day,promotion=False,models=work["models"])
    if dest.exists():
        if digest(json.loads(dest.read_text()))!=digest(artifact):
            raise ValueError("Conflicting published fit")
    else:
        publish(dest,json.dumps(artifact,allow_nan=False).encode())
    return artifact


def advance(storage, folder, day, rows, *, origin=0):
    storage.admit()
    start = origin+(day-30)*DAY
    if (len(rows)!=len(PAIRS) or any(len(r)!=720 for r in rows)
            or any(candle(bar)[0]!=start+i*HOUR for series in rows for i,bar in enumerate(series))):
        raise ValueError("Need 30 contiguous days")
    folder.mkdir(exist_ok=True, parents=True)
    checkpoint = valid_path(folder/"state.json")
    state,artifact = checkpoint_state(folder,day)
    if day==state["day"]:
        if "input" in state and state["input"]!=digest(rows):
            raise ValueError("Changed daily input")
        return state["status"]
    alarms = {}
    if state["last"] is not None:
        for i,p in enumerate(PAIRS):
            errors = state["errors"][p] if day == state["day"]+1 else []
            if day-state["last"] >= 2:
                errors.extend(settled(rows[i], rows[1-i], artifact["models"][p]))
            state["errors"][p] = errors[-96:]
            alarms[p] = alarm(state["errors"][p])
    retrain = due(state["last"],day,any(alarms.values()))
    previous = artifact
    if retrain:
        artifact = fit_checkpoint(storage,folder,day,rows,state.get("hash"))
        state.update(last=day, hash=digest(artifact), errors={p:[] for p in PAIRS})
    state.update(day=day,input=digest(rows),status=dict(day=day,alarms=alarms,retrained=retrain,active="cash"))
    state["status"]["state_hash"] = digest({k:v for k,v in state.items() if k!="status"})
    if retrain and previous is not None:
        state["status"]["comparison"] = regression(rows,previous,artifact)
    review = valid_path(folder/f"review-{day}.json")
    if review.exists():
        if json.loads(review.read_text())!=state["status"]:
            raise ValueError("Conflicting review")
    else:
        publish(review,json.dumps(state["status"]).encode())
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
    if checkpoint.exists():
        state,_ = checkpoint_state(folder,day)
        if state["day"]==day:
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
