"""Locked feature-side comparisons on protocol E's development rows only."""
import json
import statistics

import numpy as np
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .archive import MODEL_START,digest,read
from .history import History
from .indicators import stream
from .lab import DAYS,matrix,spans,tensors
from .market import PAIRS
from .storage import Storage,configure,publish
from .study import block_test
from .validation import holm

GROUPS = ("macd","bands","adx","technical","states")


def regimes(x,n):
    if n<100 or n>len(x) or not np.isfinite(x).all():
        raise ValueError("Invalid regime inputs")
    selected = x[:,[0,1,6,7,12,14]]
    scale = StandardScaler().fit(selected[:n])
    z = scale.transform(selected)
    km = KMeans(n_clusters=3,n_init=5,random_state=42).fit(z[:n])
    code = np.eye(3)[km.predict(z)]
    high = low = 0
    flags = []
    for change in z[:,0]:
        high = max(0,high+change-0.5)
        low = min(0,low+change+0.5)
        flags.append(int(high>=5)-int(low<=-5))
        if flags[-1]:
            high = low = 0
    return np.column_stack((code,flags))


def losses(tx,ty,vx,vy):
    model = make_pipeline(StandardScaler(),LogisticRegression(alpha=10,max_iter=300))
    p = model.fit(tx,ty).predict_proba(vx)[:,1]
    bins = np.minimum((10*p).astype(int),9)
    ece = sum(abs((p-vy)[bins==i].sum()) for i in range(10))/len(p)
    return (p-vy)**2,float(ece)


def compare(rows,table,indicators,day):
    fit,_,window = spans(day)
    x = table[0]
    tx,_,ty = tensors(rows,table,fit)
    vx,_,vy = tensors(rows,table,window)
    start = window[0]-48
    baseline,ece = losses(tx,ty[:,0],vx,vy[:,0])
    additions = dict(macd=indicators[:,:2],bands=indicators[:,2:4],adx=indicators[:,4:],
                     technical=indicators,states=regimes(x[:start+len(vx)],len(tx)))
    results = {}
    for name,feature in additions.items():
        a = np.column_stack((tx,feature[:len(tx)]))
        b = np.column_stack((vx,feature[start:start+len(vx)]))
        loss,err = losses(a,ty[:,0],b,vy[:,0])
        gain = baseline-loss
        results[name] = dict(gain=float(gain.mean()),nonoverlap=float(gain[::6].mean()),
                             ece=err,brier=float(loss.mean()),
                             p=max(block_test(gain.tolist(),k) for k in (24,72)))
    return dict(day=day,n=len(vy),baseline=float(baseline.mean()),ece=ece,groups=results)


def summary(folds):
    if len(folds)!=6 or {(r["day"],r["pair"]) for r in folds}!={(d,p) for d in DAYS for p in PAIRS}:
        raise ValueError("Missing fold")
    tests = [r["groups"][name] for r in folds for name in GROUPS]
    for t,p in zip(tests,holm([r["p"] for r in tests]),strict=True):
        t["adjusted"] = p
    result = {}
    for k in GROUPS:
        items = [r["groups"][k] for r in folds]
        result[k] = dict(gain=statistics.mean(v["gain"] for v in items),
                         nonoverlap=statistics.mean(v["nonoverlap"] for v in items),
                         ece=statistics.mean(v["ece"] for v in items),
                         positives=sum(v["gain"]>0 for v in items),
                         significant=sum(v["adjusted"]<=0.05 and v["gain"]>0 for v in items))
    return result


def run(history):
    store = history.storage
    store.admit()
    folder = store.root/"reports"/"F1"
    folder.mkdir(exist_ok=True,parents=True)
    data = [read(history,p,0,260,MODEL_START) for p in PAIRS]
    key = digest(data)
    folds = []
    for i,pair in enumerate(PAIRS):
        table = None
        for day in DAYS:
            store.admit()
            path = folder/f"{i}-{day}.json"
            if not path.exists():
                if table is None:
                    table = matrix(data[i],data[1-i])
                    indicators = np.asarray(list(stream(data[i])))
                row = dict(pair=pair,source=key,**compare(data[i],table,indicators,day))
                publish(path,json.dumps(dict(row=row,sha=digest(row)),allow_nan=False).encode())
            item = json.loads(path.read_text())
            row = item["row"]
            if (item["sha"]!=digest(row) or row["source"]!=key
                    or row["pair"]!=pair or row["day"]!=day):
                raise ValueError("Feature experiment conflict")
            folds.append(row)
    outcome = dict(groups=summary(folds),baseline_ece=statistics.mean(r["ece"] for r in folds),
                   baseline_brier=statistics.mean(r["baseline"] for r in folds),approved=False)
    report = dict(result=outcome,folds=folds)
    path = folder/"report.json"
    if path.exists():
        if digest(json.loads(path.read_text()))!=digest(report):
            raise ValueError("Changed F comparison")
    else:
        publish(path,json.dumps(report,allow_nan=False).encode())
    return outcome


if __name__=="__main__":
    configure()
    store = Storage()
    with store.lock("allocation"):
        h = History(store)
        try:
            print(json.dumps(run(h)))
        finally:
            h.db.close()
