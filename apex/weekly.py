"""Weekly descriptive transfer on fresh point-in-time snapshots after M2 and U2."""
from statistics import mean

from .archive import HOUR,digest
from .breadth import measure,rank
from .catalog import catalog,preflight,record
from .forward import check
from .market import DAY,MINUTE
from .rotation import BEGIN,WEEK
from .universe import as_of

START = BEGIN+8*WEEK
GROUPS = ("leaders","laggards","all")
SPEC = dict(family="weekly_quintile_hits",universe="U",lookback=30,delay=5,horizon=15,
            step=60,train_days=4,embargo_days=1,test_days=2,prior_hours=20,
            minimum=36,groups=list(GROUPS),selection="worst_half_stress_lift")
REASON = "Preregistered descriptive monitoring on fresh disjoint weekly scanner observations."


def due(now):
    # Include one pending week for deadline reporting. Never trust files as job names.
    n = max(0,(now-START-HOUR)//WEEK)
    if n>10000:
        raise ValueError("Implausible schedule clock")
    return {f"W-{i}":START+i*WEEK+HOUR for i in range(1,n+2)}


def collect(history,start):
    points = []
    for day in (0,1,2,3,5,6):
        history.storage.admit()
        if any((history.storage.data/k).exists() for k in ("HALT","PAUSE-SERVICE","PAUSE-RESEARCH")):
            raise InterruptedError("Research paused")
        for hour in range(1,24):
            t = start+day*DAY+hour*HOUR
            snapshots = []
            for minutes in (-30,0,5,20):
                stamp = t+minutes*MINUTE
                point = check(as_of(history,stamp,7*MINUTE),stamp)
                if point and point["observed_ms"]>=start+day*DAY:
                    snapshots.append(point)
                else:
                    snapshots.append(None)
            points.append((day,t,snapshots))
    return points


def sample(points):
    result = []
    for day,t,(prior,current,entry,end) in points:
        order = rank(prior,current)
        if not order:
            continue
        # A stale entry observed before the decision is not a delayed entry.
        if not entry or entry["observed_ms"]<=t or not end or end["observed_ms"]<=t+5*MINUTE:
            outcomes = {}
        else:
            outcomes = {k:v for k,v in measure(order,current,entry,end).items()
                        if entry["universe"][k]["end"]>t and end["universe"][k]["end"]>t+5*MINUTE}
        row = dict(day=day,t=t)
        for name in GROUPS:
            cohort = order[name]
            present = [outcomes[k] for k in cohort if k in outcomes]
            row[name] = dict(n=len(cohort),missing=len(cohort)-len(present),
                closer=sum(v["closer"] for v in present),**{
                k:sum(v[k]>0 for v in present)/len(cohort) for k in ("net","stress")})
        result.append(row)
    return result


def fit(train):
    halves = [[x for x in train if x["day"] in days] for days in ((0,1),(2,3))]
    if any(len(rows)<SPEC["minimum"] for rows in halves):
        return None
    if len(train)!=sum(map(len,halves)):
        raise ValueError("Invalid training interval")
    def conservative_lift(group):
        return min(mean(r[group]["stress"]-r["all"]["stress"] for r in rows) for rows in halves)
    priority = {g:conservative_lift(g) for g in GROUPS[:2]}
    rates = {}
    for cost in ("net","stress"):
        base = mean(r["all"][cost] for r in train)
        rates[cost] = {g:(sum(r[g][cost] for r in train)+20*base)/(len(train)+20) for g in GROUPS}
    return dict(priority=priority,first=max(priority,key=priority.get),rates=rates)


def forecast(samples):
    train = [s for s in samples if s["day"]<4]
    test = [s for s in samples if s["day"] in (5,6)]
    model = fit(train)
    reason = "training coverage" if model is None else "test coverage" if len(test)<36 else None
    board = []
    if not reason:
        for g in GROUPS[:2]:
            group = [s[g] for s in test]
            row = dict(group=g,n=sum(s["n"] for s in group),missing=sum(s["missing"] for s in group),
                       closer=sum(s["closer"] for s in group))
            for cost,rates in model["rates"].items():
                def loss(p):
                    return mean(x[cost]*(1-p)**2+(1-x[cost])*p*p for x in group)
                row[cost] = dict(hit=mean(x[cost] for x in group),forecast=rates[g],
                                 brier=loss(rates[g]),gain=loss(rates["all"])-loss(rates[g]))
            board.append(row)
    return dict(training_hours=len(train),test_hours=len(test),model=model,board=board,
                insufficient=reason,approved=False)


def run(history,key,now):
    schedule = due(now)
    if key not in schedule or schedule[key]>now:
        raise ValueError("Unsettled weekly block")
    start = schedule[key]-HOUR-WEEK
    with catalog(history.storage) as db:
        preflight(db,SPEC,key,REASON)
    points = collect(history,start)
    stamp = digest(points)
    with catalog(history.storage) as db:
        if db.execute("SELECT 1 FROM trials WHERE key=? AND dataset=?",(digest(SPEC),stamp)).fetchone():
            raise ValueError("Repeated observations")
    samples = sample(points)
    return dict(start=start,source=stamp,spec=SPEC,samples=samples,**forecast(samples))


def register(store,key,result):
    if (result["start"]!=START+(int(key[2:])-1)*WEEK or
            result["approved"] is not False or result["spec"]!=SPEC):
        raise ValueError("Changed weekly evidence")
    with catalog(store) as db:
        record(db,SPEC,key,result["source"],dict(receipt=digest(result)),REASON)
