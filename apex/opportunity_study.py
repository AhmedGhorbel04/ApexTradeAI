"""X. Reviewed public spot acquisition and sealed, disjoint CPU benchmarks."""
import json
import math
import time
from statistics import mean,variance,covariance

import numpy as np

from . import allocation,agent_lab
from .archive import HOUR,PAGE,digest,validate
from .catalog import candidate
from .challengers import checkpoint,passed,replay,table,STRATEGIES
from .continuity import valid_path
from .forecast import read,save
from .market import PAIRS,Spot
from .replication import reconstruct,discrepancy
from .storage import Storage,configure
from .validation import holm,require_resolution

WINDOWS = {"X1":1633046400000,"X2":1672531200000}
EXTRA = ("ADAUSDT","BNBUSDT","DOGEUSDT","LINKUSDT","SOLUSDT","XRPUSDT")
NAMES = ("BTCUSDT","ETHUSDT",*EXTRA)
FIRST,END = 41*24,80*24
HORIZONS = (3,12)
COSTS = ("base","stress")
METHODS = ("logistic","histogram","without_relative","xgboost","lightgbm","catboost",
           "river","gru","lstm","equal","adaptive")
DRAWS = 24999
REASON = "Registered transfer across separate 2021 and 2023 X archives without selection."
PINS = dict(xgboost="3.4.1",lightgbm="4.7.0",catboost="1.2.10",river="0.27.0")


def guard(store):
    if any((store.data/k).exists() for k in ("HALT","PAUSE-RESEARCH","PAUSE-SERVICE")):
        raise InterruptedError("Paused")
    store.admit()


def archive(store,key,feed=None):
    start = WINDOWS[key]
    folder = valid_path(store.data/"x-study")
    folder.mkdir(exist_ok=True)
    seal = valid_path(folder/(key+".json"))
    manifest = read(seal) if seal.exists() else None
    if manifest is None and (feed is None or feed.cutoff()<start+END*HOUR):
        raise ValueError("Missing or future X data")
    data = {}
    for name in NAMES:
        rows = []
        for first in range(0,END,PAGE):
            t = start+first*HOUR
            path = valid_path(folder/f"{name}-{t}.json")
            if path.exists():
                chunk = read(path)
            else:
                if manifest or feed is None:
                    raise ValueError("Missing retained X page")
                guard(store)
                raw = feed._get(feed._exchange.publicGetKlines,dict(symbol=name,interval="1h",
                        startTime=t,endTime=t+PAGE*HOUR-1,limit=PAGE))
                if any(r[6]!=r[0]+HOUR-1 for r in raw):
                    raise ValueError("Invalid close time")
                chunk = validate(raw,t)
                save(path,chunk)
            rows.extend(validate(chunk,t))
        data[name] = rows
    evidence = dict(key=key,start=start,hours={k:len(v) for k,v in data.items()},source=digest(data))
    if manifest is None:
        save(seal,evidence)
    elif manifest!=evidence:
        raise ValueError("Changed X data")
    return data


def collect():
    from .research_queue import folder,load
    configure()
    store = Storage()
    if not set(EXTRA)<=set(load(folder(store),"U1")["result"]["names"]):
        raise ValueError("Missing prior cohort")
    with store.lock("allocation"):
        feed = Spot(store)
        for key in WINDOWS:
            data = archive(store,key,feed)
            print(key,digest(data),sum(map(len,data.values())))


def opportunities(rows,h):
    if len(rows)!=END or h not in (1,3,6,12,24):
        raise ValueError("Unexpected horizon or coverage")
    returns = [rows[i+h+2][1]/rows[i+2][1]-1 for i in range(FIRST,END-h-2,h)]
    return dict(starts=len(returns),positive=sum(r>0 for r in returns),
                base=sum(r>.0034 for r in returns),stress=sum(r>.0068 for r in returns))


SOURCES = dict(X1="ed63b2d0119369ed2821637470588679f1584c7e22eb220d9ab4c259b8ccdb45",
               X2="bdc537e6dcf2670f284dbba07b7091c61f73f70be022a4ea4eeea0842b67ba7e")


def spec(pair,h,method):
    if h not in HORIZONS or method not in METHODS:
        raise ValueError("Unregistered hypothesis")
    opts = dict(learner=method,horizon=h,lag=2,hurdle=.0034,threshold=.55,embargo=24,
                columns=[k for k in range(16) if method!="without_relative" or k not in (12,13,15)],
                scale="training",stride=h,seed=42)
    if method in PINS:
        opts["release"] = PINS[method]
    if method in ("logistic","without_relative"):
        opts.update(alpha=10,max_iter=500)
    if method in ("xgboost","catboost","lightgbm","histogram"):
        opts.update(rounds=32,depth=3,learning_rate=.05)
    if method in ("gru","lstm"):
        opts.update(epochs=8,units=8,sequence=8)
    if method in ("equal","adaptive"):
        opts.update(members=["logistic","histogram"],calibration_days=10,minimum=40,scale_loss=10)
    return candidate(pair,40,opts)


def classify(name,x,y,b):
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.preprocessing import StandardScaler
    if name in ("gru","lstm"):
        from .recurrent import predict
        return predict(name,x,y,b)[:,0]
    scale = StandardScaler().fit(x)
    a,z = scale.transform(x),scale.transform(b)
    if name in ("logistic","without_relative"):
        model = LogisticRegression(alpha=10,max_iter=500)
    elif name=="histogram":
        model = HistGradientBoostingClassifier(max_iter=32,max_depth=3,learning_rate=.05,
                    early_stopping=False,random_state=42)
    elif name=="river":
        from river import linear_model
        online = linear_model.LogisticRegression()
        for row,label in zip(a,y[:,0],strict=True):
            online.learn_one(dict(enumerate(row)),bool(label))
        return np.array([online.predict_proba_one(dict(enumerate(row)))[True] for row in z])
    elif name=="xgboost":
        from xgboost import XGBClassifier
        model = XGBClassifier(n_estimators=32,max_depth=3,learning_rate=.05,n_jobs=1,random_state=42)
    elif name=="lightgbm":
        from lightgbm import LGBMClassifier
        model = LGBMClassifier(n_estimators=32,max_depth=3,learning_rate=.05,n_jobs=1,
                               num_leaves=8,random_state=42,verbosity=-1)
    elif name=="catboost":
        from catboost import CatBoostClassifier
        model = CatBoostClassifier(iterations=32,depth=3,learning_rate=.05,thread_count=1,
                                    random_seed=42,verbose=False,allow_writing_files=False)
    else:
        raise ValueError("Unknown model")
    model.fit(a,y[:,0].astype(int))
    if name in ("logistic","without_relative") and max(model.n_iter_)>=500:
        raise ValueError("Failed convergence")
    if name=="lightgbm":
        return model.booster_.predict(z,num_threads=1)
    return model.predict_proba(z)[:,1]


def labels(opens,starts,h):
    returns = opens[starts+h+2]/opens[starts+2]-1
    return np.column_stack((returns>.0034,returns))


def split(h):
    if h not in HORIZONS:
        raise ValueError("Unexpected horizon")
    return np.arange(48,40*24-2-h),np.arange(FIRST,END-2-h,h)


def weights(x,zones,opens,h):
    train = np.arange(48,29*24-h-2)
    cal = np.arange(30*24,40*24-h-2)
    y = labels(opens,train,h)
    loss = np.array([(classify(m,x[train-48],y,x[cal-48])-labels(opens,cal,h)[:,0])**2
                     for m in ("logistic","histogram")])
    result = {}
    for zone in sorted(set(zones[cal-48])):
        mask = zones[cal-48]==zone
        if mask.sum()>=40:
            relative = np.exp(-10*loss[:,mask].mean(axis=1))
            result[str(zone)] = float(relative[0]/relative.sum())
    return result


def probability(features,opens,config,base):
    x,zones = features
    opts = config["parameters"]
    name,h = opts["learner"],opts["horizon"]
    train,test = split(h)
    y = labels(opens,train,h)
    w = {}
    if name in ("adaptive","equal"):
        if name=="adaptive":
            w = weights(x,zones,opens,h)
        mix = np.array([w.get(k,.5) for k in zones[test-48]])
        p = mix*base["logistic"]+(1-mix)*base["histogram"]
    else:
        selected = x[:,opts["columns"]]
        p = classify(name,selected[train-48],y,selected[FIRST-48:END-48])[test-FIRST]
    if len(p)!=len(test) or not np.all((p>=0)&(p<=1)):
        raise ValueError("Invalid probabilities")
    active = test[(p>=.55)&~np.isin(zones[test-48],["thin","uncertain","abnormal"])]
    targets = {int(i)+j:True for i in active for j in range(h)}
    actual = labels(opens,test,h)[:,0]
    bins = np.minimum(9,(10*p).astype(int))
    ece = sum(abs((p-actual)[bins==j].sum()) for j in range(10))/len(test)
    return targets,dict(n=len(test),above=int((p>=.55).sum()),signals=len(active),
        forecasts=p.tolist(),outcomes=actual.astype(bool).tolist(),weights=w,
        brier=float(np.mean((p-actual)**2)),reference=float(np.mean((actual-y[:,0].mean())**2)),
        bias=float(np.mean(p-actual)),ece=float(ece))


def evaluate(data,index,cfg,base,benchmark):
    start,cpu = time.perf_counter(),time.process_time()
    pair = cfg["pair"]
    rows = data[pair.replace("/","")]
    targets,score = probability(index,np.array([r[1] for r in rows]),cfg,base)
    seconds = time.perf_counter()-start
    runs = replay(rows,pair,(FIRST,END),"challenger",targets,draws=DRAWS)
    return dict(score=score,runs=runs,benchmark=benchmark,forecast_seconds=seconds,
                cpu=time.process_time()-cpu)

def episodes(rows,peer,pair):
    policy = agent_lab.learn(pair,rows,peer,40*24)
    runs = {}
    for label,cost in zip(COSTS,(1,2),strict=True):
        runs[label] = {}
        for method in ("cash","long","agent"):
            results = []
            for t in range(FIRST,END-13,14):
                value,n = policy.get(agent_lab.state(rows,peer,t),(0,0))
                take = method=="long" or (method=="agent" and n>=5 and value>0)
                results.append(agent_lab.episode(pair,rows,t,take,cost))
            runs[label][method] = dict(n=len(results),mean=mean(r["net"] for r in results),
                trades=sum(r["completed_trades"] for r in results),
                unresolved=sum(r["unresolved"] for r in results),worst=max(r["drawdown"] for r in results))
    return dict(policy=policy,runs=runs)


def portfolios(series):
    runs = {k:{label:[] for label in COSTS} for k in allocation.RULES}
    for first in range(FIRST,END,24):
        samples = []
        for rows in series:
            close = [r[4] for r in rows[first-482:first-1]]
            samples.append([b/a-1 for a,b in zip(close,close[1:])])
        a,b = samples
        opts = allocation.policy(24*variance(a),24*variance(b),24*covariance(a,b))
        for k in allocation.RULES:
            for label,cost in zip(COSTS,(1,2),strict=True):
                runs[k][label].append(allocation.episode(series,first,opts[k],cost))
    return dict(runs=runs)


def collect_trials(store,key,data):
    from .replication import reconstruct_signals
    source = digest(data)
    if source!=SOURCES[key]:
        raise ValueError("Unregistered data digest")
    reason = REASON if key=="X2" else ""
    trials,controls,checks,aux = [],{},[],[]
    series = [data[k] for k in NAMES[:2]]
    def run(config,fn):
        guard(store)
        return checkpoint(store,key,source,config,fn,transfer=reason)
    for j,pair in enumerate(PAIRS):
        rows,peer = series[j],series[1-j]
        features = table(rows,peer)
        zones = {i+48:z for i,z in enumerate(features[1])}
        controls[pair] = {k:replay(rows,pair,(FIRST,END),k) for k in STRATEGIES}
        best = {c:max(v[c]["net"] for v in controls[pair].values()) for c in COSTS}
        for h in HORIZONS:
            base = {}
            for method in METHODS:
                cfg = spec(pair,h,method)
                trial = run(cfg,lambda:evaluate(data,features,cfg,base,best))
                if trial["benchmark"]!=best:
                    raise ValueError("Benchmark discrepancy")
                targets = reconstruct_signals(rows,zones,40,END,h,trial["score"])
                for k,c in enumerate(COSTS,1):
                    result = reconstruct(rows,pair,40,"forecast",k,targets=targets,stop=END)
                    checks.append(discrepancy(result,trial["runs"][c]))
                if method in ("logistic","histogram"):
                    base[method] = np.array(trial["score"]["forecasts"])
                trials.append(trial)
        rl = candidate(pair,40,dict(learner="episodic_mc",stride=14,hours=12,seed=42,
                                    minimum=5,exploration=.25,embargo=24))
        aux.append(run(rl,lambda:episodes(rows,peer,pair)))
    portfolio = dict(assets=list(PAIRS),methods=list(allocation.RULES),lookback_hours=480,
                     start_day=41,delay=1,episode_hours=24)
    aux.append(run(portfolio,lambda:portfolios(series)))
    return dict(source=source,trials=trials,controls=controls,checks=checks,aux=aux,
                capacity={k:{str(h):opportunities(v,h) for h in (1,3,6,12,24)}
                          for k,v in data.items()})


def decision(blocks):
    if set(blocks)!=set(WINDOWS) or len({v["source"] for v in blocks.values()})!=2:
        raise ValueError("Missing independent block")
    trials = []
    expected = [spec(p,h,m) for p in PAIRS for h in HORIZONS for m in METHODS]
    for key in WINDOWS:
        block = blocks[key]
        if ([t["spec"] for t in block["trials"]]!=expected or any(
                t["source"]!=block["source"] or t["protocol"]!=key for t in block["trials"])):
            raise ValueError("Invalid X family")
        trials.extend(block["trials"])
    p = [max(t["runs"][k]["p"] for k in COSTS) for t in trials]
    adjusted = holm(p)
    passed_rows = [passed(t,a) for t,a in zip(trials,adjusted,strict=True)]
    return dict(adjusted=adjusted,passed=passed_rows,
                replicated=[cfg for i,cfg in enumerate(expected) if passed_rows[i] and
                            passed_rows[i+len(expected)]],approved=False)


def drift_fixture():
    from copy import deepcopy
    from river import drift,linear_model
    out = {}
    for mode in ("steady","levels","concept"):
        frozen = linear_model.LogisticRegression()
        for i in range(512):
            frozen.learn_one({"x":(-1)**i},i%2==0)
        online = deepcopy(frozen)
        alarms = [[],[]]
        detectors = [drift.ADWIN(),drift.ADWIN()]
        losses = []
        start = time.perf_counter()
        for i in range(2048):
            x = (-1)**i+3*(mode=="levels" and i>=1024)
            y = (i%2==0) != (mode=="concept" and i>=1024)
            row = {"x":x}
            loss = [(model.predict_proba_one(row)[True]-y)**2 for model in (frozen,online)]
            if i>=1024:
                losses.append(loss)
            for j,v in enumerate((x,loss[0])):
                detectors[j].update(v)
                if detectors[j].drift_detected:
                    alarms[j].append(i+1)
            online.learn_one(row,y)
        out[mode] = dict(alarms=alarms,brier=np.mean(losses,axis=0).tolist(),
                         seconds=time.perf_counter()-start)
    return out


def verify(store):
    """Check control comparisons and execution from retained scores without fitting."""
    from .replication import reconstruct_signals
    doc = read(valid_path(store.root/"reports"/"opportunity-study.json"))
    blocks = doc["blocks"]
    if decision(blocks)!=doc["decision"]:
        raise ValueError("Changed decision")
    for key,b in blocks.items():
        data = archive(store,key)
        if digest(data)!=b["source"] or digest(data)!=SOURCES[key]:
            raise ValueError("Wrong archive")
        root = valid_path(store.root/"reports"/"quant"/"trials"/key)
        for t in b["trials"]+b["aux"]:
            if read(valid_path(root/(digest(t["spec"])+".json")))!=t:
                raise ValueError("Receipt mismatch")
        series = [data[k] for k in NAMES[:2]]
        for j,pair in enumerate(PAIRS):
            rows = series[j]
            zones = {i+48:z for i,z in enumerate(table(rows,series[1-j])[1])}
            best = {k:max(v[k]["net"] for v in b["controls"][pair].values()) for k in COSTS}
            for trial in b["trials"]:
                if trial["spec"]["pair"]!=pair:
                    continue
                h = trial["spec"]["parameters"]["horizon"]
                score = trial["score"]
                actual = labels(np.array([r[1] for r in rows]),split(h)[1],h)[:,0]
                if score["outcomes"]!=actual.tolist() or trial["benchmark"]!=best:
                    raise ValueError("Wrong outcomes or benchmarks")
                targets = reconstruct_signals(rows,zones,40,END,h,score)
                for k,c in enumerate(COSTS,1):
                    outcome = reconstruct(rows,pair,40,"forecast",k,targets=targets,stop=END)
                    discrepancy(outcome,trial["runs"][c])
    return digest(doc)


def study(store):
    from importlib.metadata import version
    from .catalog import inventory
    from .research_queue import available
    if any(version(k)!=v for k,v in PINS.items()):
        raise ValueError("Unexpected benchmark environment")
    if available()<2*1024**3:
        raise ValueError("Low memory")
    require_resolution(88,DRAWS)
    with store.lock("allocation"):
        inventory(store)
        path = valid_path(store.root/"reports"/"opportunity-study.json")
        try:
            blocks = {k:collect_trials(store,k,archive(store,k)) for k in WINDOWS}
            result = dict(blocks=blocks,decision=decision(blocks))
            if path.exists():
                if read(path)!=result:
                    raise ValueError("Changed X result")
            else:
                save(path,result)
            print("Verified",len(result["decision"]["passed"]),digest(result))
        except Exception as exc:
            from .continuity import journal
            journal(store,"X",int(time.time()),[dict(reason=type(exc).__name__)])
            raise


if __name__=="__main__":
    configure()
    study(Storage())
