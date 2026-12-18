"""Local operating evidence independent of quotes, model fitting and the paper ledger."""
import json
import os
import sqlite3
import time
from contextlib import closing

from .archive import digest
from .market import MINUTE
from .storage import publish


def database(store):
    path = store.data/"incidents.sqlite"
    if path.resolve()!=path:
        raise ValueError("Linked incident log")
    return path


def gaps(store):
    """Recover gaps from committed cutoffs, including those predating this monitor."""
    path = store.data/"paper.sqlite"
    if not path.exists():
        return []
    if path.resolve()!=path:
        raise ValueError("Linked ledger")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True, timeout=1)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        return [dict(previous=a, resumed=b, missing=(b-a)//MINUTE-1) for a,b in db.execute(
            """SELECT prev,t FROM (SELECT lag(t) OVER (ORDER BY t) prev,t FROM cycles)
               WHERE t-prev>? ORDER BY t""", (MINUTE,))]


def journal(store, source, at, events):
    if not events:
        return
    store.admit()
    with closing(sqlite3.connect(database(store),timeout=2)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("""CREATE TABLE IF NOT EXISTS events(
            id TEXT PRIMARY KEY, source TEXT, at INTEGER, detail TEXT)""")
        for item in events:
            stamp = item["resumed"]//1000 if source=="ledger" else at
            db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?)",
                       (digest([source,stamp,item]),source,stamp,json.dumps(item,allow_nan=False)))


def changes(previous, current, limit):
    if not previous:
        return []
    elapsed = current["time"]-previous["time"]
    events = []
    if elapsed<0:
        events.append(dict(kind="clock_regression",seconds=elapsed))
    elif elapsed>limit:
        events.append(dict(kind="heartbeat_gap",seconds=elapsed))
    if current["pid"]!=previous.get("pid"):
        events.append(dict(kind="process_change",previous=previous.get("pid"),pid=current["pid"]))
    elif "monotonic" in previous:
        step = elapsed-(current["monotonic"]-previous["monotonic"])
        if abs(step)>10:
            events.append(dict(kind="clock_discontinuity",seconds=round(step,3)))
    return events


def valid_path(path):
    if path.resolve()!=path or path.with_suffix(path.suffix+".part").is_symlink():
        raise ValueError("Linked heartbeat")
    return path


def worker_alerts(store,now):
    """Check independent receipts even when the daemon cannot report its own failure."""
    alerts = []
    for key,file,field,limit in (("watchdog","worker-health","time",90),
                                 ("collector","status","started",150),
                                 ("observer","observer","time",420)):
        try:
            path = valid_path(store.data/(file+".json"))
            if path.stat().st_size>65536:
                raise ValueError("Oversized worker state")
            data = json.loads(path.read_text())
            age = now-data[field]
            if not -1<=age<limit:
                alerts.append(key+"_stale_or_future")
            if key=="watchdog" and (data.get("journal_error") or any(
                    data[k]["status"]!="healthy" for k in ("run","observe"))):
                alerts.append("watchdog_degraded")
            if key=="collector" and (data["complete"] is not True or data.get("paper_error")
                    or not 0<=now*1000-data["cutoff_ms"]<150000):
                alerts.append("collector_incomplete")
            if key=="observer" and data["errors"]!={}:
                alerts.append("observer_errors")
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            alerts.append(key+"_unreadable")
    return alerts


def scheduled(store, tick, clock=time.time):
    """Publish task entry even on a paused, interrupted or failed queue attempt."""
    with store.lock("research"):
        path = valid_path(store.data/"research-health.json")
        now = int(clock())
        prior = json.loads(path.read_text()) if path.exists() else {}
        record = dict(time=now,pid=os.getpid(),monotonic=time.monotonic(),status="running",
                      high_water=max(now,prior.get("high_water",0)))
        events = [e for e in changes(prior,record,1800) if e["kind"]!="process_change"]
        record["worker_alerts"] = worker_alerts(store,now)
        if record["worker_alerts"]!=prior.get("worker_alerts",[]):
            events.append(dict(kind="worker_alerts",alerts=record["worker_alerts"]))
        if prior.get("status")=="running":
            events.append(dict(kind="interrupted",started=prior["time"]))
        publish(path,json.dumps(record).encode())
        try:
            journal(store,"scheduler",now,events)
            journal(store,"ledger",0,gaps(store))
            if now<record["high_water"]:
                outcome = "clock_regression"
            else:
                outcome = tick(store,now*1000)
            record.update(status="finished",outcome=outcome)
            return outcome
        except Exception as exc:
            record.update(status="failed",reason=type(exc).__name__)
            journal(store,"scheduler",now,[dict(kind="failed",reason=type(exc).__name__)])
            raise
        finally:
            record.update(finished=int(clock()))
            publish(path,json.dumps(record,allow_nan=False).encode())


def status(store,now):
    path = valid_path(store.data/"research-health.json")
    record = json.loads(path.read_text())
    age = now-record["time"]
    valid = (0<=age<=1800 and record["status"]=="finished"
             and record["time"]<=record["finished"]<=now
             and record["outcome"] not in ("review","clock_regression","low memory","paused","awaiting_clock"))
    return dict(healthy=valid, age=age, **record)
