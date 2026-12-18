"""N1. Quantify the generalization, calibration and implementation gaps without selecting a winner."""
import math

import numpy as np
from scipy.stats import rankdata

from .competition import NAMES, estimate, inputs
from .features import NAMES as FEATURES
from .forecast import read as receipt
from .lab import DAYS, backtest, candidates, matrix, spans, tensors
from .market import PAIRS


def associations(x, y):
    if len(x)!=len(y) or len(x)<3 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Invalid association sample")
    ranks = rankdata(np.column_stack((x,y)),axis=0)
    ranks -= ranks.mean(axis=0)
    ranks /= np.maximum(np.linalg.norm(ranks,axis=0),1e-12)
    return ranks[:,:-1].T @ ranks[:,-1]


def diagnose(tx,ty,train,y,p,zones,expected):
    if len(tx)!=len(train) or not np.isfinite(p).all() or not np.isfinite(train).all():
        raise ValueError("Bad predictions")
    base = float(ty[:,0].mean())
    errors = (p[:,0]-y[:,0])**2
    if not math.isclose(float(errors.mean()),expected,rel_tol=1e-9,abs_tol=1e-12):
        raise ValueError("Historical forecast has changed")
    bins = np.minimum((p[:,0]*10).astype(int),9)
    ece = sum(abs((p[:,0]-y[:,0])[bins==i].sum()) for i in range(10))/len(y)
    hit = ((p[:,0]>=0.65)&(p[:,1]>0.0034)&
           ~np.isin(zones,["abnormal","thin","uncertain"]))
    stats = {}
    for z in sorted(set(zones)):
        section = zones==z
        stats[str(z)] = dict(n=int(section.sum()),
            gain=float(np.mean((base-y[section,0])**2-errors[section])))
    return dict(train=float(np.mean((train[:,0]-ty[:,0])**2)),
                train_null=base*(1-base),test=float(errors.mean()),ece=float(ece),
                test_null=float(np.mean((base-y[:,0])**2)),std_p=float(p[:,0].std()),
                calibration_bias=float((p[:,0]-y[:,0]).mean()),
                brier_nonoverlap=float(errors[::6].mean()),alerts=int(hit.sum()),
                profitable_labels=int(sum(y[hit,1]>0.0034)),
                direction_hits=int(sum(y[hit,0])),regimes=stats)


def run(h):
    data,old,seal = inputs(h.storage,h)
    rivals = receipt(h.storage.root/"reports/I1/report.json")
    saved = {(r["pair"],r["day"]):r for r in rivals["folds"]}
    folds = []
    quality = {}
    for i,pair in enumerate(PAIRS):
        rows = data[i]
        quality[pair] = dict(hours=len(rows),inactive=sum(v[5]==0 for v in rows),
                             flat=sum(a[4]==b[4] for a,b in zip(rows,rows[1:])),
                             first=rows[0][0],last=rows[-1][0])
        table = matrix(rows,data[1-i])
        for day in DAYS:
            h.storage.admit()
            fit,_,window = spans(day)
            tx,_,ty = tensors(rows,table,fit)
            x,zones,y = tensors(rows,table,window)
            values = table[0][:window[1]-54]
            all_preds = candidates(tx,ty,values)
            reference = old[pair,day]
            extra = saved[pair,day]
            if extra["source"]!=seal:
                raise ValueError("Wrong I1 reference")
            for name in NAMES:
                all_preds[name] = estimate(name,tx,ty,values)
            results = {}
            for name,all_p in all_preds.items():
                pred = all_p[-len(x):]
                baseline = (extra if name in NAMES else reference)["models"][name]
                result = diagnose(tx,ty,all_p[:len(tx)],y,pred,zones,baseline["brier"])
                if name=="full":
                    # Shift by one more hour. Do not change the source features or threshold.
                    delayed = {window[0]+j+1:bool(v[0]>=0.65 and v[1]>0.0034 and
                        zones[j] not in ("abnormal","thin","uncertain")) for j,v in enumerate(pred)}
                    result["delayed"] = backtest(pair,rows,window,name,delayed)["base"]["net"]
                    result["original"] = reference["runs"][name]["base"]["net"]
                results[name] = result
            ranks = {k:dict(zip(FEATURES,associations(a[::6],b[::6,1]).tolist(),strict=True))
                     for k,a,b in (("fit",tx,ty),("test",x,y))}
            folds.append(dict(pair=pair,day=day,n_train=len(tx),n_test=len(x),
                disjoint=len(y[::6]),target_rate=float(y[:,0].mean()),
                above_cost=float(np.mean(y[:,1]>0.0034)),mean=float(y[::6,1].mean()),
                std=float(y[::6,1].std(ddof=1)),ranks=ranks,models=results))
    return dict(source=seal,quality=quality,folds=folds,approved=False)
