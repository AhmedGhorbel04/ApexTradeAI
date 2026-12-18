"""Verified local SQLite backups. Never replace a running or damaged account."""
import hashlib
import json
import os
import re
import sqlite3
import time
from contextlib import closing

from .storage import MIB, LowSpace, publish

DATABASES = ("paper.sqlite", "health.sqlite", "research.sqlite")
TABLES = ("cycles", "health", "models")


def checksum(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read_db(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or linked database")
    return sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=2)


def inspect_db(path,table):
    with closing(read_db(path)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
            raise ValueError("SQLite integrity failure")
        count = db.execute("SELECT count(*) FROM "+table).fetchone()[0]
        if not count:
            raise ValueError("Empty snapshot")
        details = {"rows":count}
        if table=="cycles":
            from .paper import reconcile
            t,raw = db.execute("SELECT t,state FROM cycles ORDER BY t DESC LIMIT 1").fetchone()
            state = json.loads(raw)
            reconcile(state)
            if state["cutoff"]!=t:
                raise ValueError("Account timestamp mismatch")
            details.update(cutoff=t,initial=state["initial"])
        if table=="models" and db.execute(
                "SELECT count(*) FROM models WHERE status='champion'").fetchone()[0]!=1:
            raise ValueError("Invalid champion count")
    return dict(sha256=checksum(path),bytes=path.stat().st_size,**details)


def verify(folder):
    if folder.resolve()!=folder or (folder/"receipt.json").is_symlink():
        raise ValueError("Linked backup")
    receipt = json.loads((folder/"receipt.json").read_text())
    if set(receipt["databases"])!=set(DATABASES):
        raise ValueError("Unexpected snapshot contents")
    for name,table in zip(DATABASES,TABLES):
        path = folder/name
        expected = receipt["databases"][name]
        if checksum(path)!=expected["sha256"] or inspect_db(path,table)!=expected:
            raise ValueError("Snapshot mismatch")
    return receipt


def contains(previous,current):
    """Bounded-memory comparison. Preserve a generation if any row was amended or lost."""
    known = {"cycles","fingerprints","health","failures","transitions","models","shadow"}
    with closing(read_db(previous)) as old, closing(read_db(current)) as new:
        def tables(db):
            db.execute("PRAGMA trusted_schema=OFF")
            return dict(db.execute("SELECT name,sql FROM sqlite_schema WHERE type='table'"))
        before,after = tables(old),tables(new)
        if not set(before)<=known:
            return False
        for name,ddl in before.items():
            if after.get(name)!=ddl:
                return False
            query = f"SELECT rowid,* FROM {name} ORDER BY rowid"
            later = iter(new.execute(query))
            for row in old.execute(query):
                item = next(later,None)
                while item and item[0]<row[0]:
                    item = next(later,None)
                if item!=row:
                    return False
    return True


def backup(storage,now=None):
    """One snapshot per UTC day. An incomplete generation is safe to retry."""
    with storage.lock("backup"):
        return _backup(storage,now)


def _backup(storage,now):
    now = int(time.time()) if now is None else now
    parent = storage.root/"checkpoints"/"safety"
    if parent.resolve()!=parent:
        raise ValueError("Unexpected backup link")
    folder = parent/f"utc-{now//86400}"
    if folder.resolve()!=folder:
        raise ValueError("Unexpected day path")
    if (folder/"receipt.json").is_file():
        return verify(folder)
    size = sum((storage.data/name).stat().st_size for name in DATABASES)
    if storage.measure()["available"] < size*2+8*MIB:
        raise LowSpace("Backup would breach reserve")
    folder.mkdir(parents=True,exist_ok=True)
    metadata = {}
    for name,table in zip(DATABASES,TABLES):
        storage.admit()
        target = folder/name
        temp = folder/(name+".part")
        if temp.is_symlink() or target.is_symlink():
            raise ValueError("Unexpected link")
        started = time.monotonic()
        def deadline(status,remaining,total):
            if time.monotonic()-started>30:
                raise TimeoutError("SQLite backup deadline")
        with closing(read_db(storage.data/name)) as source, closing(sqlite3.connect(temp)) as dest:
            source.backup(dest,pages=256,progress=deadline,sleep=0.1)
        metadata[name] = inspect_db(temp,table)
        os.replace(temp,target)
    receipt = dict(created=now,databases=metadata)
    publish(folder/"receipt.json",json.dumps(receipt,allow_nan=False).encode())
    verified = verify(folder)
    # Only complete, unchanged duplicate backups can expire. Preserve orphaned copies.
    keep = max(3,storage.policy.rolling_checkpoints)
    candidates = [p for p in parent.iterdir() if re.fullmatch(r"utc-[0-9]+",p.name)
                  and p.resolve()==p and (p/"receipt.json").is_file()]
    for old in sorted(candidates,key=lambda p:int(p.name[4:]),reverse=True)[keep:]:
        if old==folder or any(p.is_symlink() or p.name not in (*DATABASES,"receipt.json")
                              for p in old.iterdir()):
            continue
        try:
            prev = verify(old)
        except (ValueError,sqlite3.Error,OSError,KeyError):
            continue
        try:
            if any(prev["databases"][n]["rows"] > metadata[n]["rows"] or
                   (prev["databases"][n]["sha256"]!=metadata[n]["sha256"] and
                    not contains(old/n,folder/n)) for n in DATABASES):
                continue
        except (ValueError,sqlite3.Error,OSError,KeyError):
            continue
        for name in (*DATABASES,"receipt.json"):
            (old/name).unlink()
        old.rmdir()
    return verified
