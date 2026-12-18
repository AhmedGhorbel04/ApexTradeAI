"""Optional public historical spot flow. Never backdate availability to exchange time."""
import argparse
import json
import math
import os
import time

from .archive import digest
from .history import History
from .market import MINUTE, PAIRS, Spot, symbol
from .storage import Storage,configure,publish


def fetch(source,pair,minute):
    budget = 7
    def visit(lo,hi):
        nonlocal budget
        budget -= 1
        if budget<0:
            raise ValueError("Aggregate request budget reached")
        page = source.aggregates(pair,lo,hi)
        if not isinstance(page,list) or len(page)>1000:
            raise ValueError("Unexpected aggregate response")
        if len(page)==1000:
            if hi-lo<=1:
                raise ValueError("Ambiguous timestamp")
            middle = (lo+hi)//2
            return visit(lo,middle)+visit(middle,hi)
        out = []
        for item in page:
            key,ts,maker = item["a"],item["T"],item["m"]
            if (type(key) is not int or not 0<=key<2**63 or type(ts) is not int
                    or not lo<=ts<hi or type(maker) is not bool
                    or type(item["p"]) not in (str,float,int) or type(item["q"]) not in (str,float,int)):
                raise ValueError("Malformed aggregate")
            out.append((key,ts,float(item["p"]),float(item["q"]),maker))
        return out
    return visit(minute,minute+MINUTE)


def reconcile(rows,bar):
    minute,o,h,l,c,v = bar
    if not rows or minute%MINUTE:
        raise ValueError("Missing data or invalid boundary")
    previous = None
    for key,t,p,q,maker in rows:
        if (not minute<=t<minute+MINUTE or not 0<p<1e12 or not 0<q<1e12
                or type(maker) is not bool or
                (previous and (key!=previous[0]+1 or t<previous[1]))):
            raise ValueError("Corrupt, repeated or missing aggregate")
        previous = key,t
    prices = [r[2] for r in rows]
    qty = math.fsum(r[3] for r in rows)
    if ((prices[0],max(prices),min(prices),prices[-1])!=(o,h,l,c)
            or not math.isclose(qty,v,rel_tol=1e-10,abs_tol=1e-8)):
        raise ValueError("Candle mismatch")
    buy = math.fsum(p*q for _,_,p,q,m in rows if not m)
    sell = math.fsum(p*q for _,_,p,q,m in rows if m)
    return dict(count=len(rows),quantity=qty,buy_usdt=buy,sell_usdt=sell,
                imbalance=(buy-sell)/(buy+sell),vwap=(buy+sell)/qty)


def minute_flow(history,source,pair,t,now):
    store = history.storage
    if (pair not in PAIRS or type(t) is not int or t%MINUTE or t<=0
            or t+2*MINUTE>now):
        raise ValueError("Not a settled spot minute")
    bars = history.bars(pair,t,t+MINUTE)
    if len(bars)!=1 or bars[0][0]!=t:
        raise ValueError("Need archived minute")
    folder = store.data/"aggregate-trades"
    if folder.resolve()!=folder:
        raise ValueError("Untrusted trade path")
    folder.mkdir(exist_ok=True)
    path = folder/f"{symbol(pair)}-{t}.parquet"
    tmp = path.with_suffix(".part")
    seal = path.with_suffix(".json")
    if any(p.is_symlink() for p in (path,tmp,seal)):
        raise ValueError("Unexpected link")
    if not path.exists():
        if seal.exists():
            raise ValueError("Missing sealed history")
        store.admit()
        rows = fetch(source,pair,t)
        reconcile(rows,bars[0])
        received = time.time_ns()//1000000
        if received<t+MINUTE:
            raise ValueError("Clock mismatch")
        cols = [list(v) for v in zip(*rows)]
        history.db.execute("""COPY (SELECT unnest(?::BIGINT[]) AS id, unnest(?::BIGINT[]) AS ts,
            unnest(?::DOUBLE[]) AS price, unnest(?::DOUBLE[]) AS qty,
            unnest(?::BOOLEAN[]) AS maker, ?::BIGINT AS received)
            TO ? (FORMAT PARQUET, COMPRESSION ZSTD)""",[*cols,received,str(tmp)])
        with tmp.open("rb+") as handle:
            os.fsync(handle.fileno())
        os.replace(tmp,path)
    stored = history.db.execute("SELECT * FROM read_parquet(?) ORDER BY id",[str(path)]).fetchall()
    if not stored or len({r[5] for r in stored})!=1 or not t+MINUTE<=stored[0][5]<=time.time_ns()//1000000:
        raise ValueError("Invalid receipt time")
    values = reconcile([r[:5] for r in stored],bars[0])
    info = dict(pair=pair,minute=t,observed_ms=stored[0][5],digest=digest(stored),**values)
    if seal.exists():
        if info!=json.loads(seal.read_text()):
            raise ValueError("Changed aggregate archive")
    else:
        publish(seal,json.dumps(info,allow_nan=False).encode())
    return info


if __name__=="__main__":
    configure()
    parser = argparse.ArgumentParser()
    parser.add_argument("utc_ms",type=int)
    args = parser.parse_args()
    store = Storage()
    with store.lock("allocation"):
        h = History(store)
        try:
            spot = Spot(store)
            for pair in PAIRS:
                print(json.dumps(minute_flow(h,spot,pair,args.utc_ms,time.time_ns()//1000000)))
        finally:
            h.db.close()
