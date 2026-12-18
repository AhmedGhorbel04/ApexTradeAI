"""Read-only evidence check. No writes to checkpoints or strategy permissions."""
import json
import time

from scripts.check_uptime import assess
from scripts.verify_results import verify as audit
from .archive import digest
from .continuity import status as scheduler, gaps
from .forward import END
from .history import History
from .market import DAY, PAIRS
from .recovery import verify as verify_backup
from .storage import Storage


def read(path):
    if path.resolve()!=path or path.stat().st_size>1048576:
        raise ValueError("Untrusted receipt")
    return json.loads(path.read_text())


def fresh(now,t,limit):
    return type(t) in (int,float) and 0<=now-t<limit


def training(store,day):
    anchor = read(store.data/"monitor-start.json")
    if type(anchor) is not int or not 0<anchor<=day+1:
        raise ValueError("Invalid training anchor")
    start = max(day-30,anchor)
    present = {pair:0 for pair in PAIRS}
    if start<day:
        history = History(store)
        try:
            for pair in PAIRS:
                for d in range(start,day):
                    path = history.path(pair,d)
                    if path.resolve()!=path:
                        raise ValueError("Linked partition")
                    if len(history.day(pair,d))==1440:
                        present[pair] += 1
        finally:
            history.db.close()
    return dict(first_possible_ms=(anchor+30)*DAY,complete_days=present,
                sufficient=all(n==30 for n in present.values()))


def operations(store,now):
    root,data = store.root,store.data
    daemon = read(data/"worker-health.json")
    run = read(data/"status.json")
    observer = read(data/"observer.json")
    latest = read(root/"reports/operations/latest.json")
    uptime = assess(root,now)
    checks = audit(root)
    day = latest["observed"]//86400
    folder = root/"checkpoints/safety"/f"utc-{day}"
    if folder.resolve()!=folder:
        raise ValueError("Linked backup folder")
    receipt = verify_backup(folder)
    saved = latest["checks"]
    conditions = dict(
        uptime=uptime["passed"] is True,
        collector=run["complete"] is True and fresh(now,run["started"],150)
                  and run["started"]//60==uptime["latest_minute"],
        enabled=not any((data/f).exists() for f in ("HALT","STOP","STOP-OBSERVER","PAUSE-SERVICE")),
        watchdog=fresh(now,daemon["time"],90)
                 and all(daemon[r]["status"]=="healthy" for r in ("run","observe")),
        observer=fresh(now,observer["time"],420) and fresh(now,latest["observed"],420)
                 and 0<=latest["observed"]-observer["time"]<=30
                 and latest["errors"]==observer["errors"]=={} and saved==observer["checks"],
        audit=all(saved[k]==checks[k]==v for k,v in (("A",6),("B",8),("D",4)))
              and 0<saved["paper_cycles"]<=checks["paper_cycles"],
        backup=digest(receipt)==latest["backup"]
               and day*86400<=receipt["created"]<=latest["observed"],
        observer_window=latest["verified_window"] is True and latest["uptime"]["passed"] is True)
    return dict(passed=all(conditions.values()),conditions=conditions,window=uptime,
                paper_cycles=checks["paper_cycles"])


def report(store,now):
    result = dict(as_of=now,study_c_end_ms=END,study_c_due=now*1000>=END)
    try:
        result["ledger_gaps"] = gaps(store)
        result["scheduler"] = scheduler(store,now)
    except Exception as exc:
        result["scheduler"] = dict(healthy=False,error=type(exc).__name__)
    for key,fn,arg in (("reliability",operations,now),("training_data",training,now//86400)):
        try:
            result[key] = fn(store,arg)
        except Exception as exc:
            # Independent lanes. A missing file must never look like a passed check.
            result[key] = {"error":type(exc).__name__, "passed" if key=="reliability" else "sufficient":False}
    return result


if __name__=="__main__":
    print(json.dumps(report(Storage(),int(time.time())),allow_nan=False))
