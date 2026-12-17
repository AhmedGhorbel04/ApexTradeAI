"""Archive completed collector snapshots. Observation time is the availability floor."""
import json
import math
import re

from .context import FEEDS
from .market import DAY, MINUTE, PAIRS
from .universe import read_point, write_point


def clean(snapshot, now):
    summary = snapshot["summary"]
    end = summary["observed"]
    start = snapshot["attempted"]
    if (type(end) is not int or type(start) is not int or not 0<start<=end<=now
            or end-start>2*MINUTE):
        raise ValueError("Invalid collection times")
    books = {}
    for pair,b in snapshot["books"].items():
        if (pair not in PAIRS or type(b["observed"]) is not int or not start<=b["observed"]<=end
                or not -1<=b["imbalance"]<=1 or not 0<b["depth_usdt"]<=2e25
                or not 0<b["spread_bps"]<=20000):
            raise ValueError("Invalid book metric")
        books[pair] = {k:b[k] for k in ("observed","depth_usdt","imbalance","spread_bps")}
        if "change" in b:
            if not math.isfinite(b["change"]) or b["change"] < -1:
                raise ValueError("Invalid depth change")
            books[pair]["change"] = b["change"]
    events = {}
    for key,r in snapshot["events"].items():
        if (not re.fullmatch("[0-9a-f]{64}",key) or r["source"]!="Federal Reserve"
                or r["primary"] is not True or r["category"] not in FEEDS
                or type(r["tone"]) is not int or abs(r["tone"])>1
                or type(r["observed"]) is not int or type(r["published"]) is not int
                or not start-30*DAY<=r["published"]<=r["observed"]<=end):
            raise ValueError("Invalid event")
        events[key] = {k:r[k] for k in ("published","observed","category","tone")}
    failed = sorted(summary["errors"])
    if (summary["events"]!=len(events) or summary["book_count"]!=len(books)
            or not set(failed)<=set(FEEDS)|set(PAIRS)
            or set(PAIRS)-set(books)!=set(failed).intersection(PAIRS)):
        raise ValueError("Snapshot reconciliation failed")
    return dict(observed_ms=end,attempted=start,books=books,events=events,failed=failed)


def capture(storage, now):
    path = storage.data/"context.json"
    if not path.is_file():
        return None
    if path.is_symlink() or path.stat().st_size>512000:
        raise ValueError("Untrusted context file")
    point = clean(json.loads(path.read_text()),now)
    if now-point["observed_ms"]>20*MINUTE:
        return None
    write_point(storage,point,"context-history")
    return point["observed_ms"]


def as_of(history, at):
    point = read_point(history,at,15*MINUTE,"context-history")
    if point is None:
        return None
    end = point["observed_ms"]
    books = {p:b for p,b in point["books"].items()
             if point["attempted"]<=b["observed"]<=end and at-b["observed"]<=15*MINUTE}
    news = {}
    for topic in FEEDS:
        if topic in point["failed"]:
            news[topic] = None
            continue
        tones = [r["tone"] for r in point["events"].values()
                 if r["category"]==topic and at-DAY<=r["published"]<=r["observed"]<=end]
        news[topic] = dict(count=len(tones),tone=sum(tones)/len(tones) if tones else None)
    return dict(observed_ms=end,books=books,news=news,failed=point["failed"])
