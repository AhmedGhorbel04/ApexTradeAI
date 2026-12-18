"""Check both paper workers independently of the editor. Never override stop requests."""
import json
import os
import sqlite3
import subprocess
import sys
import time

from .storage import LowSpace, Storage, configure, publish
from .supervisor import ROLES
from .continuity import changes, journal, valid_path

SIGNALS = {"run":("status.json","started",150),"observe":("observer.json","time",420)}
TERMINAL = {"blocked","retry_limit","launch_failed","cancelled","halted","stopped"}


def read(path, default):
    if not path.exists():
        return default
    if path.is_symlink() or path.stat().st_size>65536:
        raise ValueError("Invalid local state")
    return json.loads(path.read_text())


def occupied(store, name):
    try:
        with store.lock(name):
            return False
    except OSError:
        return True


def start(store, role):
    if role not in ROLES:
        raise ValueError("Invalid role")
    python = store.root/".venv/Scripts/python.exe" if os.name=="nt" else sys.executable
    return subprocess.Popen([str(python),"-E","-B","-m","apex","watch-"+role],cwd=store.root,
                            env=dict(os.environ,APEX_AUTOMATIC="1",PYTHONDONTWRITEBYTECODE="1"),
                            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))


def inspect_role(store, role, now, previous, spawn):
    data = store.data
    resource,stop = ROLES[role]
    status,key,ttl = SIGNALS[role]
    launches = [t for t in previous.get("launches",[]) if now-t<1800]
    result = dict(launches=launches)
    if (data/"HALT").exists() or (data/stop).exists() or (data/"PAUSE-SERVICE").exists():
        return dict(result,status="suspended")
    if occupied(store,"watch-"+role) or occupied(store,resource):
        age = now-read(data/status,{}).get(key,0)
        return dict(result,status="healthy" if 0<=age<=ttl else "stale",age=age)
    recent = read(data/f"supervise-{role}.json",[])
    if recent and recent[-1]["event"] in TERMINAL:
        return dict(result,status="review_required")
    if len(launches)>=3 or launches and now-launches[-1]<90:
        return dict(result,status="rate_limited")
    store.admit()
    launches.append(now)
    try:
        child = spawn(store,role)
    except OSError:
        return dict(result,status="launch_failed")
    return dict(result,status="launching",pid=child.pid)


def tick(store, now, spawn=start):
    path = valid_path(store.data/"worker-health.json")
    old = read(path,{})
    report = dict(time=now,pid=os.getpid(),monotonic=time.monotonic(),
                  high_water=max(now,old.get("high_water",old.get("time",0))))
    events = changes(old,report,90)
    for role in ROLES:
        prior = old.get(role,{})
        if now<report["high_water"]:
            report[role] = dict(status="clock_regression",launches=prior.get("launches",[]))
            continue
        try:
            report[role] = inspect_role(store,role,now,prior,spawn)
        except Exception as exc:
            report[role] = dict(status="blocked",reason=type(exc).__name__,launches=prior.get("launches",[]))
        if report[role]["status"]!=prior.get("status"):
            events.append(dict(kind="transition",role=role,previous=prior.get("status"),
                               current=report[role]["status"]))
    try:
        journal(store,"watchdog",now,events)
    except (OSError,LowSpace,ValueError,sqlite3.Error) as exc:
        report["journal_error"] = type(exc).__name__
    publish(path,json.dumps(report,allow_nan=False).encode())
    return report


def serve():
    configure()
    store = Storage()
    with store.lock("service"):
        errors = 0
        while not (store.data/"PAUSE-SERVICE").exists():
            try:
                tick(store,int(time.time()))
                errors = 0
            except OSError:
                errors += 1
                if errors>=3:
                    raise
                time.sleep(5*errors)
                continue
            time.sleep(30)


def arm(store,role):
    """Explicit handoff after an operator-requested clean stop. No automatic rearming."""
    from .supervisor import check
    resource,name = ROLES[role]
    with store.lock("watch-"+role), store.lock(resource):
        stop = store.data/name
        journal = store.data/f"supervise-{role}.json"
        events = read(journal,[])
        if (not events or events[-1].get("event")!="stopped" or events[-1].get("code")!=0
                or not stop.is_file() or stop.is_symlink() or (store.data/"HALT").exists()
                or (store.data/"PAUSE-SERVICE").exists()):
            raise ValueError("Expected a clean manual stop and no active halt")
        check(store)
        events.append(dict(at=int(time.time()),event="armed"))
        publish(journal,json.dumps(events[-64:]).encode())
        stop.unlink()


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("role",choices=tuple(ROLES))
    configure()
    arm(Storage(),parser.parse_args().role)
