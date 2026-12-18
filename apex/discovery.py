"""Finite declarative research. No generated source or runtime execution path."""
import json
from itertools import product

from .archive import MODEL_START, digest, read
from .catalog import candidate, catalog, preflight, record as index_trial
from .features import features
from .market import PAIRS
from .replay import simulate
from .storage import publish
from .study import block_test, metrics
from .validation import holm

BUDGET = 24


def hypotheses():
    return list(product(("trend","revert","breakout"), (0.8,1.2), (False,True)))


def rule(params, observation):
    family, volume, relative = params
    x, zone, vol = observation
    if zone in ("thin","abnormal","uncertain") or x[8] < volume or (relative and x[13] < 0):
        return False
    if family == "trend":
        return x[1] > 0 and x[2] > 0 and x[4] > 0
    if family == "revert":
        return x[5] < 0.3 and x[10] < 0 and vol != "high"
    if family == "breakout":
        return x[11] > 0 and x[7] > 1
    raise ValueError("Unknown research family")


def index_summary(storage,report,dataset):
    summary = report["summary"]
    menu = {(p,params) for p in PAIRS for params in hypotheses()}
    if (summary["dataset"]!=dataset or summary["approved"]!=0 or summary["trials"]!=len(menu)
            or len(menu)>BUDGET):
        raise ValueError("Changed discovery evidence")
    with catalog(storage) as db:
        for item in report["results"]:
            pair,params = item["pair"],item["parameters"]
            identity = pair,tuple(params)
            if (identity not in menu or item["id"]!=digest([dataset,pair,params,"v1"])
                    or item["deploy"] is not False):
                raise ValueError("Changed hypothesis")
            menu.remove(identity)
            index_trial(db,candidate(pair,120,params),"discovery-v1",dataset,
                        dict(net=item["validation"]["net"],stress=item["stress"]["net"],
                             adjusted=item["adjusted"],approved=False))
        if menu:
            raise ValueError("Missing hypothesis")
    return summary


def discover(history, stopped=lambda:False):
    storage = history.storage
    folder = storage.root / "reports/discovery-v1"
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / "summary.json"
    menu = hypotheses()
    if len(menu)*len(PAIRS) > BUDGET:
        raise ValueError("Trial budget exceeded")
    data = [read(history,p,0,180,MODEL_START) for p in PAIRS]
    dataset = digest(data)
    if path.exists():
        return index_summary(storage,json.loads(path.read_text()),dataset)
    with catalog(storage) as db:
        for pair in PAIRS:
            for params in menu:
                preflight(db,candidate(pair,120,params),"discovery-v1")
    results = []
    for i,p in enumerate(PAIRS):
        rows = data[i]
        observations = {j:features(rows, data[1-i], j) for j in range(48,len(rows)-2)}
        for params in menu:
            if stopped():
                return dict(interrupted=True, trials=len(results))
            storage.admit()
            trial = digest([dataset,p,params,"v1"])
            record = folder / (trial+".json")
            if record.exists():
                results.append(json.loads(record.read_text()))
                continue
            targets = {j:rule(params,o) for j,o in observations.items()}
            item = dict(id=trial,pair=p,parameters=params,deploy=False)
            for name,first,stop,cost in (("train",50,120*24,1), ("validation",121*24,len(rows),1),
                                          ("stress",121*24,len(rows),2)):
                sim = simulate(p,rows,"research",first,stop,cost,targets=targets)
                stats, changes = metrics(sim,rows,first,stop,cost)
                item[name] = dict(net=stats["net"],drawdown=stats["drawdown"],fills=stats["fills"])
                if name == "validation":
                    item["p"] = max(block_test(changes,k) for k in (24,72))
            publish(record,json.dumps(item,allow_nan=False).encode())
            results.append(item)
    for r,pvalue in zip(results,holm([r["p"] for r in results])):
        r["adjusted"] = pvalue
        r["review"] = pvalue <= 0.05 and min(r[k]["net"] for k in ("train","validation","stress")) > 0
    results.sort(key=lambda r:r["train"]["net"]-r["train"]["drawdown"], reverse=True)
    summary = dict(dataset=dataset,trials=len(results),further_review=sum(r["review"] for r in results),
                   approved=0,positive_validation=sum(r["validation"]["net"]>0 for r in results))
    publish(path,json.dumps(dict(summary=summary,results=results),allow_nan=False).encode())
    return index_summary(storage,dict(summary=summary,results=results),dataset)
