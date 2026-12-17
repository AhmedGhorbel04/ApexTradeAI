"""Read-only reliability cross-check over actual wall time and committed cutoffs."""
import json
import sqlite3
import time
from collections import Counter
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def assess(root=ROOT, now=None):
    now = time.time() if now is None else now
    folder = root / "data"
    with closing(sqlite3.connect((folder/"health.sqlite").as_uri()+"?mode=ro", uri=True)) as db:
        rows = db.execute("""SELECT minute,cutoff,ok,alerts,halted FROM health
                           ORDER BY minute DESC LIMIT 1440""").fetchall()
    if not rows:
        return dict(passed=False,reason="No live observations")
    last = rows[0][0]
    start = max(last-1439, rows[-1][0])
    minutes = last-start+1
    rows = [r for r in rows if r[0]>=start]
    age = now-60*last
    with closing(sqlite3.connect((folder/"paper.sqlite").as_uri()+"?mode=ro", uri=True)) as db:
        committed = {row[0] for row in db.execute("SELECT t FROM cycles WHERE t>=?",((start-2)*60000,))}
    good = {}
    errors = Counter()
    halted = 0
    for minute,t,ok,alerts,halt in rows:
        errors.update(json.loads(alerts))
        halted += halt
        if ok and t in committed and abs(t//60000-minute)<=1:
            good[t] = minute
        elif ok:
            errors["unverified"] += 1
    successful = sorted(good.values())
    boundaries = [start-1,*successful,last+1]
    gap = max(b-a-1 for a,b in zip(boundaries,boundaries[1:]))
    coverage = len(good)/minutes
    marker = folder/"running.json"
    active = (marker.exists() and json.loads(marker.read_text()).get("command")=="run"
              and not (folder/"HALT").exists() and 0<=age<150)
    return dict(first_minute=start,latest_minute=last,elapsed_minutes=minutes,
                coverage=coverage,healthy_distinct=len(good),missing=minutes-len(rows),
                max_interruption_minutes=gap,halted_minutes=halted,alerts=dict(errors),
                active=active,passed=active and minutes==1440 and coverage>=0.95 and halted==0
                and not errors.get("unverified"))


if __name__=="__main__":
    print(json.dumps(assess()))
