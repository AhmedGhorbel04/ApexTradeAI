"""Shared research index for exact hypotheses. Separate from the paper and model ledgers."""
import json
import re
import sqlite3
from contextlib import closing, contextmanager

from .archive import digest
from .market import PAIRS


@contextmanager
def catalog(store):
    store.admit()
    path = store.data/"hypotheses.sqlite"
    if path.resolve()!=path:
        raise ValueError("Linked catalog")
    with closing(sqlite3.connect(path,timeout=2)) as db,db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS trials(
            key TEXT, protocol TEXT, spec TEXT NOT NULL, dataset TEXT NOT NULL,
            result TEXT NOT NULL, checksum TEXT NOT NULL, rationale TEXT NOT NULL,
            observed INTEGER DEFAULT (unixepoch()), PRIMARY KEY(key,protocol))""")
        yield db


def candidate(pair,day,parameters):
    if pair not in PAIRS or type(day) is not int or day<=0 or not parameters:
        raise ValueError("Invalid hypothesis")
    return dict(pair=pair,day=day,parameters=parameters)


def preflight(db,spec,protocol,reason=""):
    previous = db.execute("SELECT protocol FROM trials WHERE key=?",(digest(spec),)).fetchall()
    if not previous:
        return
    if any(row[0]==protocol for row in previous):
        raise ValueError("Already recorded. Recover the original experiment evidence")
    if (not isinstance(reason,str) or len(reason.strip())<24 or len(reason)>512
            or not reason.isprintable()):
        raise ValueError("Document the changed assumption before repeating this hypothesis")


def record(db,spec,protocol,dataset,result,reason=""):
    if (not re.fullmatch("[A-Za-z0-9-]{1,36}",protocol) or not re.fullmatch("[0-9a-f]{64}",dataset)
            or not isinstance(result,dict) or not result):
        raise ValueError("Invalid research receipt")
    key = digest(spec)
    receipt = digest([spec,protocol,dataset,result,reason])
    values = (json.dumps(spec,sort_keys=True),dataset,json.dumps(result,sort_keys=True),receipt,reason)
    old = db.execute("""SELECT spec,dataset,result,checksum,rationale FROM trials
                       WHERE key=? AND protocol=?""",(key,protocol)).fetchone()
    if old is not None:
        if old!=values:
            raise ValueError("Research evidence conflict")
        return
    preflight(db,spec,protocol,reason)
    db.execute("""INSERT INTO trials(key,protocol,spec,dataset,result,checksum,rationale)
                  VALUES(?,?,?,?,?,?,?)""",(key,protocol,*values))


def inventory(store):
    counts = {}
    with catalog(store) as db:
        if db.execute("PRAGMA quick_check").fetchall()!=[("ok",)]:
            raise ValueError("Damaged research index")
        for key,protocol,spec,source,result,checksum,reason in db.execute(
                "SELECT key,protocol,spec,dataset,result,checksum,rationale FROM trials"):
            config = json.loads(spec)
            if digest(config)!=key or digest([config,protocol,source,json.loads(result),reason])!=checksum:
                raise ValueError("Changed research index")
            counts[protocol] = counts.get(protocol,0)+1
    return counts
