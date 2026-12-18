"""One bounded three-symbol public quote study. No orders or account integration."""
import json
import math
import time

from .archive import digest
from .market import Quote, Spot
from .storage import Storage, configure, publish

SYMBOLS = ("BTCUSDT","ETHBTC","ETHUSDT")
KEYS = ("bidPrice","askPrice","bidQty","askQty")
DIRECTIONS = {
    "btc_first": (("BTCUSDT","ask"),("ETHBTC","ask"),("ETHUSDT","bid")),
    "eth_first": (("ETHUSDT","ask"),("ETHBTC","bid"),("BTCUSDT","bid")),
}


def parse(sample):
    start,stop = sample["start"],sample["stop"]
    raw = sample["quotes"]
    if (type(start) is not int or type(stop) is not int or not 0<start<=stop
            or not isinstance(raw,list) or len(raw)!=3 or {r["symbol"] for r in raw}!=set(SYMBOLS)):
        raise ValueError("Incomplete triangle")
    for r in raw:
        if any(type(r[k]) is not str or len(r[k])>32 for k in KEYS):
            raise ValueError("Bad quote field")
    return {r["symbol"]:Quote(start,*(float(r[k]) for k in KEYS)) for r in raw}


def screen(samples,direction):
    if len(samples)!=3:
        raise ValueError("Three observations required")
    parsed = [parse(sample) for sample in samples]
    if any(sample["stop"]-sample["start"]>1000 for sample in samples):
        return dict(status="slow")
    if any(not 1000<=b["start"]-a["stop"]<=5000 for a,b in zip(samples,samples[1:])):
        return dict(status="gap")
    path = DIRECTIONS[direction]

    def measure(sequence):
        def delta(multiplier):
            balance = 10
            fee = multiplier*0.001
            impact = multiplier*0.0005
            for quotes,(symbol,side) in zip(sequence,path,strict=True):
                q = quotes[symbol]
                buying = side=="ask"
                units = balance/(q.ask*(1+impact)) if buying else balance
                if multiplier and units>0.05*getattr(q,side+"_qty"):
                    return None
                balance = (units if buying else units*q.bid*(1-impact))*(1-fee)
                if not math.isfinite(balance) or balance<=0:
                    raise ValueError("Invalid conversion")
            return (balance/10-1)*10000
        return dict(raw_bps=delta(0),cost_bps=delta(1),stress_bps=delta(2))

    return dict(status="observed",same=measure([parsed[0]]*3),delayed=measure(parsed))


def collect(source):
    samples = []
    for _ in range(3):
        start = time.time_ns()//1000000
        rows = source.triangle_quotes()
        stop = time.time_ns()//1000000
        if not isinstance(rows,list) or len(rows)!=3:
            raise ValueError("Invalid public quote response")
        sample = dict(start=start,stop=stop,quotes=[
            {k:r[k] for k in ("symbol",*KEYS)} for r in rows])
        parse(sample)
        samples.append(sample)
        time.sleep(1.01)
    return samples


def run(store,source):
    folder = store.root/"reports"/"H1"
    if folder.resolve()!=folder:
        raise ValueError("Untrusted study path")
    folder.mkdir(parents=True,exist_ok=True)
    sealed = folder/"report.json"
    if sealed.is_symlink():
        raise ValueError("Linked result")
    sets = []
    for index in range(4):
        store.admit()
        path = folder/f"{index}.json"
        if path.is_symlink():
            raise ValueError("Linked sample")
        if not path.exists():
            if sealed.exists() or any((folder/f"{i}.json").exists() for i in range(index+1,4)):
                raise ValueError("Missing retained quote sample")
            try:
                item = dict(index=index,samples=collect(source))
            except Exception as exc:
                item = dict(index=index,error=type(exc).__name__)
            publish(path,json.dumps(dict(item=item,sha=digest(item)),allow_nan=False).encode())
        saved = json.loads(path.read_text())
        item = saved["item"]
        if digest(item)!=saved["sha"] or item["index"]!=index:
            raise ValueError("Quote study mismatch")
        sets.append(item)
        if "error" in item:
            # Never continue a live burst on transport or schema failure.
            break
    outcome = [dict(error=item["error"]) if "error" in item else {
        k:screen(item["samples"],k) for k in DIRECTIONS} for item in sets]
    report = dict(source=digest(sets),samples=outcome,approved=False)
    path = sealed
    if path.exists():
        if json.loads(path.read_text())!=report:
            raise ValueError("Changed quote evidence")
    else:
        publish(path,json.dumps(report,allow_nan=False).encode())
    return report


if __name__=="__main__":
    configure()
    store = Storage()
    with store.lock("allocation"):
        print(json.dumps(run(store,Spot(store)),allow_nan=False))
