"""Research champion ledger. No write path into the paper guard."""
import json
import math
import sqlite3
import time
from contextlib import closing, contextmanager

from .archive import digest

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS models(id TEXT PRIMARY KEY, status TEXT, evidence TEXT)",
    """CREATE TABLE IF NOT EXISTS transitions(seq INTEGER PRIMARY KEY, model TEXT,
       status TEXT, reason TEXT, observed INTEGER)""",
    """CREATE TABLE IF NOT EXISTS shadow(model TEXT, day INTEGER, net REAL, control REAL,
       brier REAL, baseline REAL, PRIMARY KEY(model,day))""",
    "CREATE UNIQUE INDEX IF NOT EXISTS one_champion ON models(status) WHERE status='champion'",
)


def transition(db, model, status, reason):
    if db.execute("UPDATE models SET status=? WHERE id=?", (status, model)).rowcount != 1:
        raise ValueError("Missing model")
    db.execute("INSERT INTO transitions(model,status,reason,observed) VALUES(?,?,?,?)",
               (model, status, reason, int(time.time())))


@contextmanager
def registry(storage):
    storage.admit()
    path = storage.data/"research.sqlite"
    if path.resolve()!=path:
        raise ValueError("Linked research database")
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN IMMEDIATE")
        for ddl in SCHEMA:
            db.execute(ddl)
        if not db.execute("SELECT id FROM models WHERE status='champion'").fetchone():
            db.execute("INSERT OR IGNORE INTO models VALUES('cash','reserve','{}')")
            transition(db, "cash", "champion", "default")
        yield db


def register(db, model, evidence):
    payload = json.dumps(evidence, sort_keys=True, allow_nan=False)
    prior = db.execute("SELECT evidence,status FROM models WHERE id=?", (model,)).fetchone()
    if prior:
        if prior[0] != payload:
            raise ValueError("Version collision")
        return prior[1]
    if model == "cash" or not model:
        raise ValueError("Invalid model")
    numeric = ("adjusted_p","stress_net","excess","drawdown","brier_gain")
    qualified = (all(type(evidence[k]) in (int,float) and math.isfinite(evidence[k]) for k in numeric)
                 and evidence["independent"] is True and evidence["all_folds"] is True
                 and 0 <= evidence["adjusted_p"] <= 0.05 and evidence["stress_net"] > 0
                 and evidence["excess"] > 0 and 0 <= evidence["drawdown"] <= 0.05
                 and 0 < evidence["brier_gain"] <= 1)
    db.execute("INSERT INTO models VALUES(?, 'new', ?)", (model, payload))
    status = "shadow" if qualified else "rejected"
    transition(db, model, status, "independent evaluation")
    return status


def observe(db, model, day, net, control, brier, baseline):
    if (type(day) is not int or day<0 or not all(type(x) in (float,int) and math.isfinite(x)
            for x in (net, control, brier, baseline))
            or not (-1 < net <= 1 and -1 < control <= 1 and 0 <= brier <= 1 and 0 <= baseline <= 1)):
        raise ValueError("Invalid daily observation")
    status = db.execute("SELECT status FROM models WHERE id=?", (model,)).fetchone()
    if model == "cash" or not status or status[0] not in ("champion","shadow"):
        raise ValueError("Ineligible model")
    last = db.execute("SELECT max(day) FROM shadow WHERE model=?", (model,)).fetchone()[0]
    if last is not None and day != last+1:
        raise ValueError("Nonconsecutive shadow scores")
    db.execute("INSERT INTO shadow VALUES(?,?,?,?,?,?)", (model,day,net,control,brier,baseline))
    window = db.execute("""SELECT net,control,brier,baseline FROM shadow
                           WHERE model=? ORDER BY day DESC LIMIT 30""", (model,)).fetchall()
    recent = window[:7]
    deteriorated = (any(x[0] <= -0.01 for x in recent) or
                    (len(recent) == 7 and (sum(x[0]-x[1] for x in recent) < -0.01
                                           or sum(x[2]-x[3] for x in recent) > 0.14)))
    if deteriorated:
        transition(db, model, "retired", "loss or calibration alarm")
        if status[0] == "champion":
            transition(db, "cash", "champion", "rollback")
    elif len(window) == 30 and status[0] == "shadow":
        if (math.prod(1+x[0] for x in window) > max(1, math.prod(1+x[1] for x in window))
                and sum(x[2]-x[3] for x in window) < 0):
            old = db.execute("SELECT id FROM models WHERE status='champion'").fetchone()[0]
            transition(db, old, "reserve", "superseded")
            transition(db, model, "champion", "30 daily shadow evaluations")
        else:
            transition(db, model, "retired", "shadow gate failed")


def expire(db,today):
    """Retire missing daily evidence after one full settlement day. UTC day numbers."""
    if type(today) is not int or today<1:
        raise ValueError("Invalid settlement day")
    changed = []
    rows = db.execute("""SELECT id,status,(SELECT max(day) FROM shadow WHERE model=id),
             (SELECT max(observed) FROM transitions WHERE model=id)
             FROM models WHERE id!='cash' AND status IN ('shadow','champion')""").fetchall()
    for model,status,last,started in rows:
        # The registration day itself may be incomplete.
        if last is None:
            if started is not None and 0<=today-started//86400<=2:
                continue
        elif today-2<=last<today:
            continue
        transition(db,model,"retired","missing or future daily evidence")
        changed.append(model)
        if status=="champion":
            transition(db,"cash","champion","stale evidence rollback")
    return changed


def import_b(storage):
    seal = json.loads((storage.data / "study-B.json").read_text())
    results = json.loads((storage.root / "reports/study-B.json").read_text())
    if seal["report"] != digest(results):
        raise ValueError("Unverified evidence")
    with registry(storage) as db:
        for name in sorted(results[0]["candidates"]):
            folds = [(f, f["candidates"][name]) for f in results]
            final = folds[-2:]
            evidence = dict(independent=True, all_folds=name in seal["shadow_candidates"],
                            source=seal["report"], adjusted_p=max(s["adjusted_p"] for _,s in final),
                            stress_net=min(s["stress"]["net"] for _,s in folds),
                            excess=min(s["base"]["net"]-max(f["controls"].values()) for f,s in folds),
                            drawdown=max(s["base"]["drawdown"] for _,s in folds),
                            brier_gain=min(f["baseline"]["brier"]-s["brier"] for f,s in folds),
                            zones={f["pair"]:s["regime_brier"] for f,s in final})
            register(db, "B1-"+name, evidence)
        return dict(db.execute("SELECT id,status FROM models ORDER BY id"))
