"""J1. Research-only cross-venue price differences without funds, orders or transfers."""
import json
import math
import statistics
import time

import ccxt

from .archive import digest
from .forecast import save, read
from .history import History
from .market import MINUTE, PAIRS, candle
from .pulse import robust
from .storage import Storage, configure

CODES = {"BTC/USDT":"XBTUSDT", "ETH/USDT":"ETHUSDT"}
STEP = 5*MINUTE


def parse(response, pair, end):
    if response["error"]!=[]:
        raise ValueError("Kraken returned an error")
    payload = response["result"]
    if set(payload)!={CODES[pair],"last"}:
        raise ValueError("Unexpected instrument")
    rows = payload[CODES[pair]]
    if not 2<=len(rows)<=721:
        raise ValueError("Unexpected page length")
    out = []
    previous = 0
    for raw in rows[:-1]:
        if len(raw)!=8 or type(raw[0]) is not int or type(raw[7]) is not int or raw[7]<0:
            raise ValueError("Malformed venue row")
        bar = candle([raw[0]*1000,*raw[1:5],raw[6]])
        if bar[0]%STEP or bar[0]<=previous:
            raise ValueError("Repeated or misaligned row")
        previous = bar[0]
        if end-600*STEP<=bar[0]<end and raw[7]>0 and bar[-1]>0:
            out.append(bar)
    return out


def investigate(local, remote, end):
    def index(rows):
        idx = {}
        for row in rows:
            t,_,_,_,c,v = candle(row)
            if t in idx or t%STEP or not end-600*STEP<=t<end:
                raise ValueError("Invalid study timestamp")
            idx[t] = c if v>0 else None
        return idx
    a,b = index(local), index(remote)
    premiums = []
    for i in range(600):
        t = end-(600-i)*STEP
        premiums.append(10000*math.log(b[t]/a[t]) if a.get(t) and b.get(t) else None)
    fit = [v for v in premiums[:360] if v is not None]
    result = dict(joined=600-premiums.count(None),missing=premiums.count(None),fit=len(fit))
    if len(fit)<300:
        return dict(result,status="insufficient")
    center,scale = robust(fit,0.5)
    events,usable = [],0
    for i in range(372,594,6):
        start,delay,finish = (premiums[j] for j in (i,i+1,i+6))
        if None in (start,delay,finish):
            continue
        usable += 1
        if abs(start-center)>=2*scale:
            side = math.copysign(1,start-center)
            events.append((side*(start-finish),side*(delay-finish)))
    return dict(result,status="descriptive" if usable else "insufficient",
                center_bps=center,scale_bps=scale,usable=usable,events=len(events),
                converged=sum(x>0 for x,_ in events),
                mean_change_bps=statistics.mean(x for x,_ in events) if events else None,
                delayed_mean_bps=statistics.mean(y for _,y in events) if events else None,
                above_hurdle=sum(x>100 and y>100 for x,y in events),
                above_stress=sum(x>200 and y>200 for x,y in events))


def collect(history,client):
    store = history.storage
    store.admit()
    folder = store.root/"reports/J1"
    if folder.resolve()!=folder:
        raise ValueError("Linked result directory")
    folder.mkdir(parents=True,exist_ok=True)
    anchor, path = folder/"anchor.json",folder/"report.json"
    if any(f.is_symlink() for f in folder.iterdir()):
        raise ValueError("Linked evidence")
    if not anchor.exists():
        if any(folder.iterdir()):
            raise ValueError("Study anchor missing")
        now = time.time_ns()//1000000
        save(anchor,dict(end=(now-MINUTE)//STEP*STEP,started=now))
    meta = read(anchor)
    end = meta["end"]
    if end!=(meta["started"]-MINUTE)//STEP*STEP:
        raise ValueError("Invalid anchor")
    results = {}
    for i,p in enumerate(PAIRS):
        local = history.bars(p,end-600*STEP,end,5)
        file = folder/f"{i}.json"
        if not file.exists():
            if path.exists():
                raise ValueError("Missing sealed data")
            if i:
                time.sleep(1.1)
            try:
                start = time.time_ns()//1000000
                if not end<=start<=end+90*STEP:
                    raise ValueError("Study interval no longer available")
                raw = client.publicGetOHLC(dict(pair=CODES[p],interval=5))
                rows = parse(raw,p,end)
                saved = dict(pair=p,rows=rows,received=time.time_ns()//1000000,end=end)
            except Exception as exc:
                saved = dict(pair=p,error=type(exc).__name__,end=end)
            save(file,saved)
        item = read(file)
        if item["pair"]!=p or item["end"]!=end:
            raise ValueError("Changed venue sample")
        if "error" in item:
            results[p] = dict(error=item["error"])
            break
        if not end<=item["received"]<=time.time_ns()//1000000:
            raise ValueError("Impossible receipt time")
        results[p] = dict(**investigate(local,item["rows"],end),
                          local=digest(local),remote=digest(item),received=item["received"])
    report = dict(approved=False,end=end,results=results)
    if not path.exists():
        save(path,report)
    if read(path)!=report:
        raise ValueError("Changed J1 comparison")
    return report


if __name__=="__main__":
    configure()
    store = Storage()
    client = ccxt.kraken({"enableRateLimit":True,"timeout":10000})
    client.urls["api"]["public"] = "https://api.kraken.com"
    client.session.trust_env = False
    with store.lock("allocation"):
        history = History(store)
        try:
            print(json.dumps(collect(history,client),allow_nan=False))
        finally:
            history.db.close()
