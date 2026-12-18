"""Protocol O1. Only historical development folds. No access to trading or model promotion."""
from itertools import combinations

import numpy as np
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .allocation import weights
from .catalog import candidate, catalog, preflight, record
from .causes import associations
from .competition import inputs
from .evolution import episode
from .features import NAMES
from .lab import DAYS, backtest, matrix, spans
from .market import PAIRS
from .postmortem import describe
from .validation import holm

ARCH = {"rotation":"Relative strength 6h + 24h","horizons":"Regime logistic 1/6/24h",
        "products":"Logistic + 3 training interactions"}
PAIRS_OF_COLUMNS = tuple(combinations(range(8),2))


def training_indices(span):
    start,end = span
    if start<48 or end-start<=24:
        raise ValueError("Insufficient history")
    return np.arange(start,end-24)


def learn_mix(pred,up,zones):
    if pred.shape!=(len(up),3) or not np.isfinite(pred).all() or len(zones)!=len(up):
        raise ValueError("Invalid calibration")
    out = {}
    for zone in sorted(set(zones)):
        take = zones==zone
        if take.sum()>=40:
            raw = np.exp(-10*np.mean((pred[take]-up[take,None])**2,axis=0))
            out[str(zone)] = (raw/raw.sum()).tolist()
    return out


def augment(x,idx,y):
    products = np.column_stack([x[:,i]*x[:,j] for i,j in PAIRS_OF_COLUMNS])
    score = associations(products[idx[::6]],y[::6])
    keep = np.argsort(-abs(score),kind="stable")[:3]
    names = [NAMES[i]+"*"+NAMES[j] for i,j in PAIRS_OF_COLUMNS]
    return np.column_stack((x,products[:,keep])),dict(scores=dict(zip(names,score.tolist())),
                                                     selected=[names[i] for i in keep])


def forecast(table,other,prices,day):
    fit,cal,window = spans(day)
    train = training_indices(fit)
    valid = training_indices(cal)
    test = np.arange(window[0],window[1]-6)
    tx,cv,ts = train-48,valid-48,test-48
    x,z = table
    up = prices[train+6]/prices[train]-1
    augmented,detail = augment(x,tx,up)

    def prob(features,horizon,indices):
        model = make_pipeline(StandardScaler(),LogisticRegression(alpha=10,max_iter=300))
        model.fit(features[tx],prices[train+horizon]>prices[train])
        return model.predict_proba(features[indices])[:,1]

    values = np.column_stack([prob(x,k,np.r_[cv,ts]) for k in (1,6,24)])
    mix = learn_mix(values[:len(cv)],prices[valid+6]>prices[valid],z[cv])
    coeff = np.asarray([mix.get(str(zone),[1/3]*3) for zone in z[ts]])
    probs = {"horizons":np.sum(values[len(cv):]*coeff,axis=1),"products":prob(augmented,6,ts)}
    momentum = x[ts,1:3]
    safe = ~np.isin(z[ts],["thin","uncertain","abnormal"])
    signals = {"rotation":safe & ((momentum>0)&(momentum>other[ts,1:3])).all(axis=1)}
    for name,features in (("horizons",x),("products",augmented)):
        move = make_pipeline(StandardScaler(),Ridge(alpha=100)).fit(features[tx],up).predict(features[ts])
        signals[name] = safe & (probs[name]>=0.65) & (move>0.0034)
    # No test labels until all decisions are frozen.
    label = prices[test+6]>prices[test]
    scores = {name:float(np.mean((p-label)**2)) for name,p in probs.items()}
    info = dict(mix=mix,products=detail,brier=scores,
                null=float(np.mean(((up>0).mean()-label)**2)),
                signals={name:int(v.sum()) for name,v in signals.items()})
    return {k:dict(zip(test.tolist(),v.tolist(),strict=True)) for k,v in signals.items()},info


def index(store,result):
    with catalog(store) as db:
        for trial in result["trials"]:
            record(db,trial["spec"],"O1",result["source"],trial["row"])


def run(h):
    data,_,seal = inputs(h.storage,h)
    specs = {(day,p,name):candidate(p,day,dict(family=name,design=arch))
             for day in DAYS for p in PAIRS for name,arch in ARCH.items()}
    with catalog(h.storage) as db:
        for spec in specs.values():
            preflight(db,spec,"O1")
    tables = [matrix(series,data[1-i]) for i,series in enumerate(data)]
    daily,folds,trials = [],[],[]
    for day in DAYS:
        h.storage.admit()
        window = spans(day)[2]
        maps = []
        for i,pair in enumerate(PAIRS):
            rows = data[i]
            targets,info = forecast(tables[i],tables[1-i][0],np.array([r[4] for r in rows]),day)
            maps.append(targets["rotation"])
            folds.append(dict(pair=pair,day=day,**info))
            for name in ARCH:
                test = backtest(pair,rows,window,name,targets[name])
                trials.append(dict(spec=specs[day,pair,name],run=test,null=info["null"],
                                   loss=info["brier"].get(name)))
        for first in range(*window,24):
            funding = weights(data,first)["target"]
            item = dict(first=first,weights=funding)
            for name,w in (("equal",[0.5,0.5]),("adaptive",funding)):
                item[name] = [episode(data,first,w,maps,m) for m in (1,2)]
            daily.append(item)
    adjusted = holm([v["run"]["p"] for v in trials])
    for item,p in zip(trials,adjusted,strict=True):
        spec,test = item["spec"],item["run"]
        name = spec["parameters"]["family"]
        item["row"] = describe("O1",str(spec["day"]),spec["pair"],name,ARCH[name],
                               test["base"],test["stress"],p,item["null"],item["loss"])
    return dict(source=seal,trials=trials,folds=folds,daily=daily,approved=False)
