"""Bounded foreground recovery of a single paper worker. No OS services."""
import json
import os
import signal
import sqlite3
import subprocess
import sys
import time
from threading import Event

from scripts.verify_results import check_ledger
from .storage import publish

ROLES = {"run":("writer","STOP"), "observe":("maintenance","STOP-OBSERVER")}
DELAYS = (10,60,300)


def check(storage):
    storage.admit()
    ledger = storage.data/"paper.sqlite"
    marker = storage.data/"paper-head.json"
    if ledger.exists():
        if ledger.is_symlink():
            raise ValueError("Untrusted ledger")
        check_ledger(ledger)
        if marker.exists():
            from .paper import verify_tail
            from contextlib import closing
            head = json.loads(marker.read_text())
            with closing(sqlite3.connect(ledger.as_uri()+"?mode=ro",uri=True)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("BEGIN")
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fingerprints'").fetchone():
                    latest = verify_tail(db,head)
                else:
                    if "checksum" in head:
                        raise ValueError("Lost integrity records")
                    latest = db.execute("SELECT t,state FROM cycles ORDER BY t DESC LIMIT 1").fetchone()
                if not latest or head["cutoff"]>latest[0] or head["initial"]!=json.loads(latest[1])["initial"]:
                    raise ValueError("Ledger checkpoint conflict")
    elif marker.exists() or (storage.data/"health.sqlite").exists():
        raise ValueError("Missing paper history")


def spawn(storage,role):
    if role not in ROLES:
        raise ValueError("Unknown worker")
    return subprocess.Popen([sys.executable,"-m","apex",role],cwd=storage.root,
                            env=dict(os.environ,APEX_SUPERVISED="1"),
                            stdin=subprocess.DEVNULL,
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))


def supervise(storage,role,done,launch=spawn,clock=time.monotonic):
    resource,name = ROLES[role]
    stop = storage.data/name
    halt = storage.data/"HALT"
    journal = storage.data/f"supervise-{role}.json"
    recent = []

    def record(event,**fields):
        recent.append(dict(at=int(time.time()),event=event,**fields))
        publish(journal,json.dumps(recent[-64:]).encode())
        del recent[:-64]

    with storage.lock("watch-"+role):
        if journal.is_file():
            if journal.is_symlink() or journal.stat().st_size>32768:
                raise ValueError("Invalid recovery journal")
            history = json.loads(journal.read_text())
            if not isinstance(history,list):
                raise ValueError("Invalid recovery journal")
            recent.extend(history[-64:])
        with storage.lock(resource):
            if halt.exists():
                record("halted")
                return 1
            # Only an explicit operator launch consumes a prior manual stop.
            if os.environ.get("APEX_AUTOMATIC")=="1":
                if stop.exists() or (recent and recent[-1]["event"] not in ("launch","unexpected_exit","armed")):
                    return 1
            else:
                stop.unlink(missing_ok=True)
        failures = 0
        while not done.is_set() and not stop.exists() and not halt.exists():
            try:
                with storage.lock(resource):
                    check(storage)
            except (OSError,RuntimeError,ValueError,sqlite3.Error,KeyError,TypeError) as exc:
                record("blocked",reason=type(exc).__name__)
                return 1
            if done.is_set() or stop.exists() or halt.exists():
                break
            record("launch",attempt=failures+1)
            started = clock()
            try:
                child = launch(storage,role)
            except OSError as exc:
                record("launch_failed",reason=type(exc).__name__)
                return 1
            while child.poll() is None:
                if done.wait(1) or stop.exists() or halt.exists():
                    stop.touch()
                    # Worker will check STOP before its next operation. Never force kill.
                    child.wait()
                    break
            code = child.returncode
            if code==0 or stop.exists() or halt.exists() or done.is_set():
                record("stopped",code=code)
                return int(code!=0)
            if clock()-started>=1800:
                failures = 0
            if failures>=len(DELAYS):
                record("retry_limit",code=code)
                return 1
            delay = DELAYS[failures]
            record("unexpected_exit",code=code,retry_seconds=delay)
            failures += 1
            for _ in range(delay):
                if stop.exists() or halt.exists() or done.wait(1):
                    break
        record("cancelled")
        return 0


def main(storage,role):
    done = Event()
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,lambda *_:done.set())
    return supervise(storage,role,done)
