"""Operational observations. Synthetic replay and wall-clock records never mix."""
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from .archive import MODEL_START, read
from .market import MINUTE, PAIRS
from .paper import step
from .storage import Storage, publish

WINDOW = 1440


def record(storage, result):
    # Store failures as well as successes. Missing minutes count against coverage.
    from .continuity import valid_path
    tick = int(result["started"] // 60)
    complete = bool(result["complete"] and "paper" in result and not result.get("paper_error"))
    issues = [k for k in result if k == "error" or k.endswith("_error")]
    with closing(sqlite3.connect(valid_path(storage.data / "health.sqlite"), timeout=1)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("""CREATE TABLE IF NOT EXISTS health(
            minute INTEGER PRIMARY KEY, cutoff INTEGER, ok INTEGER, alerts TEXT, halted INTEGER)""")
        db.execute("INSERT OR IGNORE INTO health VALUES(?,?,?,?,?)",
                   (tick,result.get("cutoff_ms"),int(complete),json.dumps(issues),int((storage.data/"HALT").exists())))
        if issues:
            db.execute("""CREATE TABLE IF NOT EXISTS failures(minute INTEGER,stage TEXT,kind TEXT,
                        PRIMARY KEY(minute,stage,kind))""")
            for key in issues:
                value = result[key]
                kind = value if isinstance(value,str) and value.isidentifier() and len(value)<=64 else "unknown"
                db.execute("INSERT OR IGNORE INTO failures VALUES(?,?,?)",(tick,key,kind))
        first = db.execute("SELECT min(minute) FROM health").fetchone()[0]
        lo = max(first,tick-WINDOW+1)
        cycles,ok,halted,unique = db.execute("""SELECT count(*),sum(ok),sum(halted),
            count(DISTINCT CASE WHEN ok THEN cutoff END) FROM health WHERE minute BETWEEN ? AND ?""",
                                           (lo,tick)).fetchone()
    elapsed = tick-lo+1
    return dict(observed_minutes=elapsed,expected=WINDOW,cycles=cycles,complete=ok,
                distinct=unique,halts=halted,coverage=unique/elapsed,
                passed=elapsed>=WINDOW and unique>=WINDOW*0.95 and halted==0)


def rehearsal(history):
    """One observation per historical hour. Synthetic book, no actual orders."""
    source = history.storage
    source.admit()
    data = [read(history,p,0,30,MODEL_START) for p in PAIRS]
    with tempfile.TemporaryDirectory(dir=source.root / ".cache/tmp") as tmp:
        storage = Storage(Path(tmp),source.policy)
        duplicates = 0
        for i, (btc,eth) in enumerate(zip(*data)):
            t = btc[0]
            items = {}
            for p,row in zip(PAIRS,(btc,eth)):
                mid = row[1]
                quote = dict(observed_ms=t,bid=mid*0.9999,ask=mid*1.0001,bid_qty=1,ask_qty=1)
                items[p] = dict(complete=True,quote=quote)
            sample = dict(complete=True,cutoff_ms=t,pairs=items)
            if i % 24 == 0:
                storage = Storage(Path(tmp),source.policy)
            account = step(storage,sample,{},dict.fromkeys(PAIRS,0.001),t+500,10000)
            if account["equity"] != 10000 or account["positions"]:
                raise ValueError("Unexpected activity")
            if i%24==0:
                duplicate = step(storage,sample,{},dict.fromkeys(PAIRS,0.001),t+600,10000)
                duplicates += duplicate.get("duplicate",False)
        with closing(sqlite3.connect(storage.data/"paper.sqlite")) as db:
            count = db.execute("SELECT count(*) FROM cycles").fetchone()[0]
            if count!=720 or duplicates!=30 or db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise ValueError("Soak invariant failed")
    result = dict(replay_only=True, simulated_hours=count, duplicate_rejections=duplicates,
                  observed_live_minutes=0, account="cash")
    folder = source.root / "reports"
    folder.mkdir(exist_ok=True)
    publish(folder/"rehearsal.json",json.dumps(result).encode())
    return result
