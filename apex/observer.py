"""Bounded local audits alongside the paper process. No orders or strategy changes."""
import json
import os
import signal
import sqlite3
import subprocess
import sys
import time
from threading import Event

from scripts.check_uptime import assess
from scripts.verify_results import verify as verify_results
from .archive import digest
from .forward import END, review
from .history import History
from .recovery import backup
from .storage import Storage, configure, publish


def inspect(storage, clock=time.time):
    storage.admit()
    folder = storage.root/"reports"/"operations"
    folder.mkdir(parents=True,exist_ok=True)
    now = int(clock())
    evidence = dict(observed=now, uptime=assess(storage.root,now), errors={})
    try:
        from .pulse import sample
        evidence["pulse"] = sample(storage,int(clock()*1000))
    except Exception as exc:
        evidence["pulse_error"] = type(exc).__name__
    try:
        from .shifts import monitor as shifts
        evidence["shifts"] = shifts(storage,int(clock()*1000))
    except Exception as exc:
        evidence["shift_error"] = type(exc).__name__
    try:
        from .context_history import capture
        evidence["context_ms"] = capture(storage,int(clock()*1000))
    except Exception as exc:
        evidence["errors"]["context"] = type(exc).__name__
    try:
        from .trends import monitor
        evidence["trends"] = monitor(storage,clock)
    except Exception as exc:
        # Optional research must not change operational eligibility.
        evidence["trend_error"] = type(exc).__name__
    try:
        from .forecast import monitor as forecasts
        evidence["forecast"] = forecasts(storage,clock)
    except Exception as exc:
        evidence["forecast_error"] = type(exc).__name__
    try:
        evidence["checks"] = verify_results(storage.root)
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError) as exc:
        evidence["errors"]["audit"] = type(exc).__name__
    try:
        evidence["backup"] = digest(backup(storage,now))
    except (OSError,sqlite3.Error,ValueError,RuntimeError,KeyError) as exc:
        evidence["errors"]["backup"] = type(exc).__name__
    if now*1000>=END:
        history = History(storage)
        try:
            evidence["study_c"] = review(history)["status"]
        except Exception as exc:
            evidence["errors"]["study_c"] = type(exc).__name__
        finally:
            history.db.close()
    else:
        evidence["study_c"] = "pending"
    evidence["storage"] = storage.measure()
    evidence["verified_window"] = bool(evidence["uptime"]["passed"] and not evidence["errors"])
    payload = json.dumps(evidence,allow_nan=False).encode()
    publish(folder/"latest.json",payload)
    bucket = folder/f"hour-{now//3600}.json"
    if not bucket.exists():
        publish(bucket,payload)
    if evidence["verified_window"] and not (folder/"first-window.json").exists():
        publish(folder/"first-window.json",payload)
    return evidence


def refresh_public(storage,now,previous):
    slot = now//3600
    if slot==previous or any((storage.data/name).exists() for name in
                             ("HALT","STOP-OBSERVER","PAUSE-SERVICE","DISABLE-CONTEXT")):
        return previous
    try:
        subprocess.run([sys.executable,"-E","-B","-m","apex.intelligence"],
                       cwd=storage.root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL,timeout=45,check=True,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except (OSError,subprocess.SubprocessError) as exc:
        try:
            publish(storage.data/"public-context-error.json",
                    json.dumps(dict(slot=slot,error=type(exc).__name__)).encode())
        except OSError:
            print("Could not record public context error",flush=True)
    return slot


def main():
    configure()
    storage = Storage()
    done = Event()
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,lambda *_:done.set())
    stop = storage.data/"STOP-OBSERVER"
    marker = storage.data/"observer.json"
    last_public = None
    with storage.lock("maintenance"):
        if os.environ.get("APEX_SUPERVISED")!="1":
            with storage.lock("watch-observe"):
                stop.unlink(missing_ok=True)
        try:
            while not done.is_set() and not stop.exists():
                heartbeat = dict(pid=os.getpid(),time=int(time.time()))
                try:
                    result = inspect(storage)
                    heartbeat["checks"] = result["checks"] if "checks" in result else {}
                    heartbeat["errors"] = result["errors"]
                except Exception as exc:
                    heartbeat["errors"] = {"observer":type(exc).__name__}
                publish(marker,json.dumps(heartbeat).encode())
                print(json.dumps(heartbeat),flush=True)
                deadline = time.monotonic()+300
                if not heartbeat["errors"] and not done.is_set():
                    last_public = refresh_public(storage,int(time.time()),last_public)
                while time.monotonic()<deadline and not done.wait(2) and not stop.exists():
                    pass
        finally:
            marker.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
