"""Public context snapshots only. Never follow links or execute feed content."""
import hashlib
import json
import math
import re
import time
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree

import requests

from .market import DAY, PAIRS
from .storage import publish

FEEDS = {"monetary":"press_monetary", "regulatory":"press_bcreg"}


def events(raw, category, now):
    if category not in FEEDS or len(raw)>256000:
        raise ValueError("Unknown or oversized feed")
    text = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper() or "\x00" in text:
        raise ValueError("Forbidden XML declaration")
    found = {}
    for item in ElementTree.fromstring(text).findall("./channel/item")[:100]:
        title = " ".join((item.findtext("title") or "").split()).casefold()
        try:
            date = parsedate_to_datetime(item.findtext("pubDate") or "")
            if date.tzinfo is None:
                continue
            timestamp = int(date.timestamp()*1000)
        except (TypeError, ValueError, OverflowError):
            continue
        if not title or len(title)>500 or not 0 <= now-timestamp <= 30*DAY:
            continue
        words = set(re.findall("[a-z]+",title))
        tone = len(words & {"ease","eases","growth","expansion","improves"}) - len(
            words & {"stress","risk","decline","failure","contraction"})
        key = hashlib.sha256(f"{timestamp}:{title}".encode()).hexdigest()
        found[key] = dict(category=category, source="Federal Reserve", primary=True,
                          published=timestamp, observed=now, tone=max(-1,min(1,tone)))
    return found


def visible(records, at):
    return [r for r in records.values() if r["published"] <= r["observed"] <= at
            and at-r["published"] <= 30*DAY]


def book(raw):
    levels = {}
    for side in ("bids","asks"):
        pts = [(float(p),float(q)) for p,q in raw[side]]
        prices = [p for p,_ in pts]
        if (len(pts)!=10 or len(set(prices))!=10 or prices!=sorted(prices,reverse=side=="bids")
                or not all(0 < p < 1e12 and 0 < q < 1e12 for p,q in pts)):
            raise ValueError("Bad depth")
        levels[side] = sum(p*q for p,q in pts)
    bid, ask = float(raw["bids"][0][0]), float(raw["asks"][0][0])
    if bid>=ask:
        raise ValueError("Crossed market")
    total = sum(levels.values())
    if not math.isfinite(total):
        raise ValueError("Nonfinite depth")
    return dict(imbalance=(levels["bids"]-levels["asks"])/total, depth_usdt=total,
                spread_bps=20000*(ask-bid)/(ask+bid))


def collect(storage, source):
    storage.admit()
    path = storage.data / "context.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    now = time.time_ns()//1000000
    if 0 <= now-old.get("attempted",0)<900000:
        return old["summary"]
    records = {k:r for k,r in old.get("events",{}).items() if now-r["published"]<=30*DAY}
    books, errors = {}, {}
    for p in PAIRS:
        try:
            b = book(source.depth(p))
            b["observed"] = time.time_ns()//1000000
            prior = old.get("books",{}).get(p)
            if prior and 0 < b["observed"]-prior["observed"] <= 3600000:
                b["change"] = b["depth_usdt"]/prior["depth_usdt"]-1
            books[p] = b
        except (Exception,) as exc:
            errors[p] = type(exc).__name__
    with requests.Session() as client:
        client.trust_env = False
        for category,feed in FEEDS.items():
            try:
                url = f"https://www.federalreserve.gov/feeds/{feed}.xml"
                with client.get(url, timeout=(3,5), stream=True, allow_redirects=False) as resp:
                    if resp.status_code!=200:
                        raise ValueError("Unavailable feed")
                    raw = resp.raw.read(256001,decode_content=True)
                for key,event in events(raw,category,time.time_ns()//1000000).items():
                    records.setdefault(key,event)
            except Exception as exc:
                errors[category] = type(exc).__name__
    summary = dict(observed=time.time_ns()//1000000, book_count=len(books), events=len(records), errors=errors)
    publish(path,json.dumps(dict(summary=summary,events=records,books=books,attempted=now),
                            allow_nan=False).encode())
    return summary
