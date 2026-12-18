"""Bounded public context snapshots. No model, signal or ledger access."""
import json
import math
import re
import time

import requests

from .archive import digest
from .forecast import read, save
from .market import DAY
from .storage import Storage, configure

URLS = {
    "sentiment":"https://api.alternative.me/fng/?limit=2",
    "blocks":"https://blockstream.info/api/blocks",
    "global":"https://api.alternative.me/v2/global/",
    "bitcoin":"https://api.alternative.me/v2/ticker/1/",
}
MAX_AGE = {"sentiment":2*DAY,"blocks":2*3600000,"global":6*3600000}


def fetch(name):
    with requests.Session() as client:
        client.trust_env = False
        with client.get(URLS[name],headers={"Accept-Encoding":"identity"},timeout=(3,5),
                        stream=True,allow_redirects=False) as res:
            if res.status_code!=200 or res.headers.get("Content-Encoding","identity")!="identity":
                raise ValueError("Unavailable context")
            payload = res.raw.read(65537)
            if len(payload)>65536:
                raise ValueError("Oversize context")
            return json.loads(payload)


def integer(value):
    if type(value) is int or (type(value) is str and re.fullmatch("[0-9]{1,15}",value)):
        return int(value)
    raise ValueError("Invalid integer")


def parse(name,raw,now):
    if name=="blocks":
        if not isinstance(raw,list) or len(raw)!=10:
            raise ValueError("Expected ten recent blocks")
        heights = []
        ids = set()
        transactions = 0
        for i,b in enumerate(raw):
            key = b["id"]
            height,count = integer(b["height"]),integer(b["tx_count"])
            if (not re.fullmatch("[0-9a-f]{64}",key) or key in ids or not 0<count<100000
                    or height<=0 or (i and (height!=heights[-1]-1
                    or raw[i-1]["previousblockhash"]!=key))):
                raise ValueError("Inconsistent blocks")
            ids.add(key)
            heights.append(height)
            transactions += count
        at = integer(raw[0]["timestamp"])*1000
        info = dict(source="Blockstream Esplora",height=heights[0],tip=raw[0]["id"],
                    last_ten_transactions=transactions)
    elif name=="sentiment":
        if raw["metadata"]["error"] is not None:
            raise ValueError("Provider failure")
        a,b = raw["data"]
        at = integer(a["timestamp"])*1000
        value,prior = integer(a["value"]),integer(b["value"])
        if (not 0<=value<=100 or not 0<=prior<=100
                or not 23*3600000<=at-integer(b["timestamp"])*1000<=25*3600000):
            raise ValueError("Invalid index")
        info = dict(source="Alternative.me",fear_greed=value,daily_change=value-prior)
    elif name=="global":
        if raw["metadata"]["error"] is not None:
            raise ValueError("Provider failure")
        d = raw["data"]
        at = integer(d["last_updated"])*1000
        share,cap = d["bitcoin_percentage_of_market_cap"],d["quotes"]["USD"]["total_market_cap"]
        if (not all(type(x) in (int,float) and math.isfinite(x) for x in (share,cap))
                or not 0<share<100 or not 0<cap<1e18):
            raise ValueError("Invalid global market")
        info = dict(source="Alternative.me",reported_share=share,capitalization_usd=cap)
    else:
        raise ValueError("Unknown public source")
    if not 0<=now-at<=MAX_AGE[name]:
        raise ValueError("Stale publication")
    return dict(info,published=at,observed=now)


def dominance(global_row,raw,now):
    if raw["metadata"]["error"] is not None:
        raise ValueError("Ticker error")
    btc = raw["data"]["1"]
    stamp = integer(btc["last_updated"])*1000
    cap = btc["quotes"]["USD"]["market_cap"]
    total = global_row["capitalization_usd"]
    # The initial pilot recorded the unverified field under the provider's percent label.
    share = global_row.get("reported_share",global_row.get("btc_percent"))
    if (btc["symbol"]!="BTC" or type(cap) not in (int,float) or not 0<cap<total
            or not global_row["observed"]<=now or not 0<=now-stamp<=MAX_AGE["global"]
            or abs(global_row["published"]-stamp)>900000):
        raise ValueError("Inconsistent ticker")
    computed = 100*cap/total
    scales = [m for m in (1,100) if math.isclose(m*share,computed,rel_tol=0.02,abs_tol=0.02)]
    if len(scales)!=1:
        raise ValueError("Ambiguous market share")
    return dict(source="Alternative.me",btc_percent=share*scales[0],scale=scales[0],
                capitalization_usd=total,observed=now,published=min(global_row["published"],stamp))


def visible(item,now):
    return {k:v for k,v in item["values"].items()
            if k in MAX_AGE and (k!="global" or "scale" in v)
            and v["published"]<=v["observed"]<=now and now-v["published"]<=MAX_AGE[k]}


def latest(store,now):
    """Local published copy only. Never start a network call from the dashboard."""
    file = store.data/"public-context"/"latest.json"
    if not file.exists():
        return {}
    if file.resolve()!=file or file.stat().st_size>32768:
        raise ValueError("Unexpected context path")
    item = read(file)
    if not 0<=now//3600000-item["slot"]<=1:
        return {}
    return dict(values=visible(item,now),errors=sorted(item["errors"]))


def collect(store, getter=fetch, clock=time.time):
    store.admit()
    directory = store.data/"public-context"
    if directory.resolve()!=directory:
        raise ValueError("Linked context")
    directory.mkdir(exist_ok=True)
    start = int(clock()*1000)
    # Persist a reservation before network access. Do not retry a failed or interrupted slot.
    slot = start//3600000
    marker = directory/f"{slot}.started"
    file = directory/f"{slot}.json"
    if marker.is_symlink() or file.is_symlink():
        raise ValueError("Linked evidence")
    if not file.exists():
        if marker.exists():
            raise ValueError("Interrupted acquisition")
        marker.touch(exist_ok=False)
        item = dict(slot=slot,values={},errors={},research_only=True)
        for name in MAX_AGE:
            try:
                raw = getter(name)
                observed = int(clock()*1000)
                if not start<=observed<start+60000:
                    raise ValueError("Clock discontinuity")
                item["values"][name] = parse(name,raw,observed)
            except Exception as exc:
                item["errors"][name] = type(exc).__name__
        save(file,item)
    item = read(file)
    if item["slot"]!=slot:
        raise ValueError("Changed snapshot")
    row = item["values"].pop("global",None)
    if row is None:
        return item
    verified = directory/f"{slot}-dominance.json"
    guard = verified.with_suffix(".started")
    if verified.is_symlink() or guard.is_symlink():
        raise ValueError("Linked verification")
    if not verified.exists():
        guard.touch(exist_ok=False)
        check = dict(source=digest(row))
        try:
            raw = getter("bitcoin")
            check["verified"] = dominance(row,raw,int(clock()*1000))
        except Exception as exc:
            check["error"] = type(exc).__name__
        save(verified,check)
    check = read(verified)
    if check["source"]!=digest(row):
        raise ValueError("Changed dominance evidence")
    if "verified" in check:
        item["values"]["global"] = check["verified"]
    else:
        item["errors"]["global"] = check["error"]
    return item


if __name__=="__main__":
    configure()
    store = Storage()
    with store.lock("intelligence"):
        data = collect(store)
        current = store.data/"public-context"/"latest.json"
        if current.is_symlink():
            raise ValueError("Linked pointer")
        save(current,data)
        print(json.dumps(dict(values=visible(data,int(time.time()*1000)),errors=data["errors"])))
