"""Bounded, market-data-only top-of-book recording and delayed spot IOC replay."""
import asyncio
import gzip
import json
import math
import statistics
import time
from dataclasses import replace

import aiohttp

from .archive import digest
from .continuity import valid_path
from .market import MINUTE, PAIRS, symbol
from .risk import authorize
from .storage import Storage, configure, publish

STREAMS = {symbol(p).lower()+"@depth20@100ms":p for p in PAIRS}
URL = "wss://data-stream.binance.vision/stream?streams="+"/".join(STREAMS)


def decode(message,observed):
    obj = json.loads(message)
    if not isinstance(obj,dict) or obj.get("stream") not in STREAMS:
        raise ValueError("Unrecognized book")
    data = obj["data"]
    def side(name,direction):
        raw = data[name]
        if type(raw) is not list or len(raw)!=20:
            raise ValueError("Incomplete depth")
        levels = []
        for level in raw:
            if type(level) is not list or len(level)!=2 or not all(type(v) is str for v in level):
                raise ValueError("Invalid level")
            price,size = map(float,level)
            if not (0<price<=1e9 and 0<size<=1e9):
                raise ValueError("Invalid book values")
            if levels and direction*(price-levels[-1][0])<=0:
                raise ValueError("Unsorted depth")
            levels.append([price,size])
        return levels
    bids,asks = side("bids",-1),side("asks",1)
    seq = data["lastUpdateId"]
    if (bids[0][0]>=asks[0][0] or type(seq) is not int or seq<=0
            or type(observed) is not int or observed<=0):
        raise ValueError("Invalid book header")
    return dict(pair=STREAMS[obj["stream"]],received=observed,seq=seq,bids=bids,asks=asks)


def measure(book,prior=None):
    if prior and (book["pair"]!=prior["pair"] or book["seq"]<=prior["seq"] or
                  not 0<=book["received"]-prior["received"]<=1500):
        raise ValueError("Repeated, stale or reordered book")
    def depth(row,key):
        return math.fsum(p*q for p,q in row[key][:10])
    bid,bq = book["bids"][0]
    ask,aq = book["asks"][0]
    mid = (bid+ask)/2
    left,right = depth(book,"bids"),depth(book,"asks")
    change = None
    if prior:
        change = (left+right)/(depth(prior,"bids")+depth(prior,"asks"))-1
    return dict(spread=1e4*(ask-bid)/mid,imbalance=(left-right)/(left+right),
                microprice=(ask*bq+bid*aq)/(bq+aq),depth=left+right,change=change,
                depleted=change is not None and change<-.5)


def summarize(books):
    result = {}
    for pair in PAIRS:
        series = [b for b in books if b["pair"]==pair]
        if len(series)<2:
            raise ValueError("Insufficient joint stream")
        stats = [measure(b,series[i-1] if i else None) for i,b in enumerate(series)]
        result[pair] = dict(n=len(series),span_ms=series[-1]["received"]-series[0]["received"],
            spread_bps=statistics.median(s["spread"] for s in stats),
            depth=statistics.median(s["depth"] for s in stats),
            depleted=sum(s["depleted"] for s in stats),
            max_gap_ms=max(b["received"]-a["received"] for a,b in zip(series,series[1:])))
    return result


async def reject_redirect(*args):
    raise ValueError("Redirect refused")


async def capture(store,seconds=15):
    if type(seconds) is not int or not 3<=seconds<=60:
        raise ValueError("Recording must be 3 to 60 seconds")
    def paused():
        return any((store.data/k).exists() for k in ("HALT","PAUSE-SERVICE","PAUSE-RESEARCH"))
    def clock():
        return time.time_ns()//1000000
    with store.lock("depth"):
        if paused():
            raise InterruptedError("Capture paused")
        store.admit()
        trace = aiohttp.TraceConfig()
        trace.on_request_redirect.append(reject_redirect)
        latest,books = {},[]
        duplicates = 0
        async with aiohttp.ClientSession(trust_env=False,cookie_jar=aiohttp.DummyCookieJar(),
                timeout=aiohttp.ClientTimeout(total=10),trace_configs=[trace]) as client:
            async with client.ws_connect(URL,compress=0,max_msg_size=16384) as ws:
                start,wall = time.monotonic(),clock()
                while time.monotonic()-start<seconds:
                    if len(books)+duplicates>=1800:
                        raise ValueError("Stream budget exceeded")
                    if paused():
                        raise InterruptedError("Capture paused")
                    msg = await asyncio.wait_for(ws.receive(),2)
                    t = clock()
                    if books and t<books[-1]["received"]:
                        raise ValueError("Reordered local observations")
                    if abs((t-wall)-1000*(time.monotonic()-start))>500:
                        raise ValueError("Discontinuous local clock")
                    if msg.type in (aiohttp.WSMsgType.CLOSE,aiohttp.WSMsgType.CLOSED):
                        raise aiohttp.ServerDisconnectedError()
                    if msg.type!=aiohttp.WSMsgType.TEXT:
                        raise ValueError("Incomplete feed")
                    book = decode(msg.data,t)
                    prior = latest.get(book["pair"])
                    if prior and prior["seq"]==book["seq"]:
                        if prior["bids"]!=book["bids"] or prior["asks"]!=book["asks"]:
                            raise ValueError("Conflicting duplicate")
                        duplicates += 1
                        continue
                    measure(book,prior)
                    latest[book["pair"]] = book
                    books.append(book)
        end = clock()
        stats = summarize(books)
        if any(b["received"]-wall>1500 for b in
               (next(b for b in books if b["pair"]==pair) for pair in PAIRS)) or any(
                end-b["received"]>2000 for b in latest.values()):
            raise ValueError("Missing edge of capture")
        folder = store.data/"depth"
        valid_path(folder).mkdir(exist_ok=True)
        path = valid_path(folder/f"{wall}.json.gz")
        if path.exists() or paused():
            raise ValueError("Capture no longer writable")
        payload = dict(start=wall,books=books,duplicates=duplicates,summary=stats)
        stamp = digest(payload)
        store.admit()
        publish(path,gzip.compress(json.dumps(dict(data=payload,sha256=stamp)).encode(),compresslevel=3))
        return dict(summary=stats,duplicates=duplicates,sha256=stamp,bytes=path.stat().st_size)


def load(path):
    valid_path(path)
    with gzip.open(path,"rb") as handle:
        raw = handle.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:
        raise ValueError("Oversized stream file")
    wrapper = json.loads(raw)
    data = wrapper["data"]
    if digest(data)!=wrapper["sha256"] or len(data["books"])>1800:
        raise ValueError("Changed stream file")
    last = data["start"]
    for book in data["books"]:
        validate(book)
        if book["received"]<last:
            raise ValueError("Reordered local observations")
        last = book["received"]
    if data["summary"]!=summarize(data["books"]):
        raise ValueError("Changed stream file")
    return data


def validate(book):
    pair = book["pair"]
    if pair not in PAIRS:
        raise ValueError("Unknown instrument")
    # Revalidate archived normalized levels before replay.
    data = {k:[[str(p),str(q)] for p,q in book[k]] for k in ("bids","asks")}
    data["lastUpdateId"] = book["seq"]
    msg = dict(stream=symbol(pair).lower()+"@depth20@100ms",data=data)
    if decode(json.dumps(msg),book["received"])!=book:
        raise ValueError("Changed book")


def execute(books,state,target,volume,closed,*,latency=250,ttl=1000,stress=1,halted=False):
    """Single hypothetical IOC at the first observed eligible snapshot after latency.

    Supply one instrument and one decision. The caller supplies the previous closed
    minute's volume and its UTC end. No updates to a ledger or external system.
    """
    if (not books or type(latency) is not int or type(ttl) is not int or not 1<=latency<=ttl<=1500
            or type(stress) is not int or stress not in (1,2)):
        raise ValueError("Invalid delay or cost scenario")
    first = books[0]
    validate(first)
    start = first["received"]
    pair = first["pair"]
    if (type(closed) is not int or closed!=start//MINUTE*MINUTE or type(volume) not in (float,int)
            or not math.isfinite(volume) or volume<0 or type(halted) is not bool):
        raise ValueError("Stale volume")
    def veto(reason):
        return dict(reason=reason,units=0.,fee=0.,state=state)
    def request(book):
        mid = (book["asks"][0][0]+book["bids"][0][0])/2
        return authorize(pair,state,closed,mid,target,measure(book)["spread"]*stress,volume,halted)
    amount,reason = request(first)
    if not amount:
        return veto(reason)
    prior = first
    for book in books[1:]:
        validate(book)
        stats = measure(book,prior)
        prior = book
        wait = book["received"]-start
        if wait>ttl or book["received"]//MINUTE!=start//MINUTE:
            return veto("expired")
        if wait<latency:
            continue
        allowed,reason = request(book)
        if not allowed or allowed*amount<=0:
            return veto(reason)
        buying = amount>0
        if buying and stats["depleted"]:
            return veto("depletion")
        side = "asks" if buying else "bids"
        sign = 1 if buying else -1
        remaining = min(abs(amount),abs(allowed))
        units = value = 0.
        for price,size in book[side]:
            # Conservative 1% of displayed size. No passive queue inference.
            if abs(price/book[side][0][0]-1)>.0015:
                break
            take = min(remaining,size*.01)
            units += take
            value += take*price
            remaining -= take
            if remaining<=0:
                break
        mid = (book["asks"][0][0]+book["bids"][0][0])/2
        price = mid+(value/units-mid)*stress+sign*mid*.0005*stress
        notional = units*price
        fee = notional*.001*stress
        if price<=0 or (buying and notional>.05*(state.cash-fee)):
            return veto("gap_veto")
        if not buying and remaining==0 and abs(allowed)==abs(amount)==state.units:
            units = state.units
        left = state.units+sign*units
        if left<0:
            return veto("invalid")
        cash = state.cash-sign*price*units-fee
        new = replace(state,cash=cash,units=left,last_fill=book["received"],
                      peak=max(state.peak,cash+left*mid),entry=price if buying else state.entry if left else 0.)
        return dict(reason="partial" if units<abs(amount)-1e-12 else "filled",
                    units=sign*units,price=price,fee=fee,delay=wait,
                    cancelled=max(0.,abs(amount)-units),state=new)
    return veto("expired")


async def recover(store,seconds=15):
    """Start a fresh sample after a transient disconnect. Never merge sessions."""
    from .continuity import journal
    for attempt in range(3):
        try:
            result = await capture(store,seconds)
            return dict(result,attempts=attempt+1)
        except (aiohttp.ClientSSLError,aiohttp.ServerFingerprintMismatch):
            raise
        except (aiohttp.ClientConnectionError,TimeoutError) as exc:
            journal(store,"depth",int(time.time()),[dict(attempt=attempt+1,reason=type(exc).__name__)])
            if attempt==2:
                raise
            await asyncio.sleep(2**attempt)


if __name__=="__main__":
    configure()
    print(json.dumps(asyncio.run(recover(Storage()))))
