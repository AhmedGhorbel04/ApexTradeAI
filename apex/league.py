"""Prequential scores: predictions are frozen before a later price outcome is available."""
import math
import statistics
from collections import defaultdict

from .archive import digest
from .market import PAIRS

METHODS = ("logistic","prevalence","conditional")


def ticket(p, prior, issued):
    same = []
    for row in prior[-90:]:
        if not row["issue"]<row["end"]<=row["available"]<=issued:
            raise ValueError("Unsettled training input")
        if row["regime"]==p["regime"]:
            same.append(row["outcome"])
    base = p["base"]
    conditional = (12*base+sum(same))/(12+len(same))
    values = dict(logistic=p["p_up"],prevalence=base,conditional=conditional)
    if not all(type(x) in (int,float) and 0<=x<=1 for x in values.values()):
        raise ValueError("Invalid forecast probability")
    return dict(methods=values,matched=len(same),version="L1",training=digest(same))


def result(p, model, issue, end, settled, move):
    if (not issue<end<=settled or not math.isfinite(move) or move<=-1
            or p["league"]["version"]!="L1"):
        raise ValueError("Invalid evaluation")
    direction = int(move>0)
    values = p["league"]["methods"]
    if set(values)!=set(METHODS) or not all(0<=v<=1 for v in values.values()):
        raise ValueError("Unexpected competition")
    if values["logistic"]!=p["p_up"] or values["prevalence"]!=p["base"]:
        raise ValueError("Changed reference")
    return dict(issue=issue,end=end,available=settled,model=model,regime=p["regime"],
                outcome=direction,loss={k:(v-direction)**2 for k,v in values.items()})


def deterioration(errors):
    if len(errors)<30:
        return False
    if not all(0<=e<=1 for e in errors):
        raise ValueError("Invalid errors")
    reference = statistics.mean(errors[:24])
    excess = 0
    for value in errors[24:]:
        excess = max(0,excess+value-reference-0.025)
    return excess>=1.5


def board(rows):
    if any(r["end"]>s["issue"] for r,s in zip(rows,rows[1:])):
        raise ValueError("Duplicate or overlapping prediction")
    def summarize(group):
        values = {k:[r["loss"][k] for r in group] for k in METHODS}
        means = {k:statistics.mean(v) for k,v in values.items()}
        return dict(n=len(group),brier=means,ranking=sorted(means,key=means.get),
                    alerts=[k for k,v in values.items() if deterioration(v)])
    out = dict(approved=False,n=len(rows))
    if rows:
        out.update(summarize(rows))
        for key in ("regime","model"):
            groups = defaultdict(list)
            for row in rows:
                groups[row[key]].append(row)
            out[key] = {name:summarize(block) for name,block in groups.items()}
    return out


def record(rows, prediction, actual, now):
    if "settled_ms" not in actual:
        return  # Legacy scores have no independently recorded availability time.
    if actual["settled_ms"]>now or actual["forecast"]!=digest(prediction):
        raise ValueError("Inconsistent forecast receipt")
    for pair in PAIRS:
        p = prediction["pairs"][pair]
        if "league" in p:
            rows[pair].append(result(p,prediction["model"],prediction["observed"],
                                     prediction["end"],actual["settled_ms"],actual["scores"][pair]["move"]))
