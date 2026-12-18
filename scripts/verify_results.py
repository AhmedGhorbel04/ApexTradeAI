"""Read-only cross-check independent of the trading, training and simulation code."""
import hashlib
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(test, message):
    if not test:
        raise ValueError(message)


def check_ledger(path):
    """The deployed policy permits zero entries. Review this gate before any policy change."""
    positions = {}
    cash = None
    count = 0
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("BEGIN")
        db.execute("PRAGMA trusted_schema=OFF")
        require(db.execute("PRAGMA quick_check").fetchone()[0]=="ok","Database corruption")
        sealed = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fingerprints'").fetchone()
        if sealed:
            require(not db.execute("SELECT 1 FROM fingerprints LEFT JOIN cycles USING(t) "
                                   "WHERE cycles.t IS NULL LIMIT 1").fetchone(),"Orphaned fingerprint")
        query = ("SELECT t,state,audit,checksum FROM cycles LEFT JOIN fingerprints USING(t) ORDER BY t"
                 if sealed else "SELECT t,state,audit,NULL FROM cycles ORDER BY t")
        started = False
        lifecycle = False
        last = 0
        for t,encoded,audit,checksum in db.execute(query):
            state,events = json.loads(encoded),json.loads(audit)
            if started or checksum is not None or "integrity_version" in state:
                started = True
                actual = hashlib.sha256(f"{t}\n{encoded}\n{audit}".encode()).hexdigest()
                require(checksum==actual and state.get("integrity_version")==1,"Changed or missing ledger fingerprint")
            if cash is None:
                cash = state["initial"]
                require(100<=cash<=1_000_000,"Invalid funding")
            require(all(state[k]==cash for k in ("initial","day_open","peak","equity","cash"))
                    and all(state[k]==0 for k in ("pnl","daily_pnl","drawdown","realized","fees"))
                    and state["positions"]==state["last"]=={}
                    and state["drawdown_stop"] is state["daily_stop"] is False,"Cash policy violation")
            require(t>last and t==state["cutoff"] and t%60000==0,"Bad chronology")
            require(set(events)=={"BTC/USDT","ETH/USDT"},"Bad market coverage")
            lifecycle = lifecycle or any("execution" in e for e in events.values())
            last = t
            for p,e in events.items():
                order = e["order"]
                price,qty = order["price"],order["units"]
                quote = e["quote"]
                require(0<quote["bid"]<=quote["ask"]<1e12 and 0<quote["bid_qty"]<1e12
                        and 0<quote["ask_qty"]<1e12 and t<=quote["observed_ms"]<=t+90000
                        and math.isfinite(e["volatility"]) and e["volatility"]>=0,"Invalid quote history")
                expected = "cash" if e["intent"]["strategy"]=="cash" else "unapproved"
                require(qty==price==0 and order["reason"] in ("halt",expected,"liquidity"),
                        "Unauthorized decision")
                if lifecycle:
                    status = "no_action" if order["reason"]=="cash" else "vetoed"
                    require(e.get("execution")==dict(id=f"{t}/{p}",status=status,
                            remaining_units=0,time_in_force=None,pending=False),"Execution state mismatch")
                require(math.isclose(e["fee"],abs(qty*price)*0.001),"Fee mismatch")
                if qty:
                    side = "ask" if qty>0 else "bid"
                    reference = e["quote"][side]*(1+math.copysign(0.0005,qty))
                    require(math.isclose(price,reference),"Unexpected simulated price")
                cash -= price*qty+e["fee"]
                positions[p] = positions.get(p,0)+qty
                require(positions[p]>=0 and cash>=0,"Borrowing")
                recorded = state["positions"].get(p,{}).get("units",0)
                require(math.isclose(positions[p],recorded),"Position mismatch")
            value = cash+sum(positions[p]*e["quote"]["bid"] for p,e in events.items())
            require(math.isclose(cash,state["cash"]) and math.isclose(value,state["equity"]),"Equity mismatch")
            count += 1
        require(not sealed or started,"Missing fingerprint history")
    require(count>0,"Empty ledger")
    return count


def verify(root=ROOT):
    results = {}
    for name in ("A","B"):
        filename = f"study-{name}.json"
        content = json.loads((root/"reports"/filename).read_text())
        seal = json.loads((root/"data"/filename).read_text())
        require(hashlib.sha256(json.dumps(content,sort_keys=True).encode()).hexdigest()==seal["report"],
                "Changed study")
        if name=="A":
            records = [s for s in content["folds"] if "adjusted_p" in s]
            require(len(content["folds"])==64 and len(records)==6,"Unexpected study A count")
            for r in records:
                fee, slip = 0.001*r["stress"],0.0007*r["stress"]
                independent = (1+r["passive_price_change"])*(1-fee)/(1+fee)*(1-slip)/(1+slip)-1
                require(math.isclose(independent,r["passive_net"],abs_tol=1e-12),"Passive return mismatch")
        else:
            records = [v for f in content if f["training_days"]==300 for v in f["candidates"].values()]
            require(len(content)==6 and len(records)==8,"Unexpected study B count")
            for r in records:
                require(sum(b["count"] for b in r["calibration"])==r["count"],"Calibration mismatch")
        # Validate the rejection rationale for these specific immutable studies.
        require(all(r.get("base",r)["net"]<=0 and r["adjusted_p"]==1 for r in records),
                "Recheck decision")
        results[name] = len(records)
    if (root/"data/study-D.json").exists():
        d = json.loads((root/"reports/study-D.json").read_text())
        seal = json.loads((root/"data/study-D.json").read_text())
        require(hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()==seal["report"],
                "Allocation record changed")
        require(set(d["outcomes"])=={"parity","equal","minimum_variance","target"},"Allocation family")
        for name,episodes in d["outcomes"].items():
            require([e["day"] for e in episodes]==list(range(270,360)),"Allocation days")
            require(all(len(e["weights"])==2 and min(e["weights"])>=0
                        and max(e["weights"])<=0.8 and sum(e["weights"])<=1 for e in episodes),
                    "Invalid capital funding")
            stats = seal["comparison"][name]
            for mode,metric in (("base","mean"),("stress","stress")):
                value = math.fsum(e[mode]["net"] for e in episodes)/len(episodes)
                require(math.isclose(value,stats[metric]),"Allocation mean mismatch")
            missing = sum(e[k]["unresolved"] for e in episodes for k in ("base","stress"))
            require(missing==stats["unresolved"] and not (missing and stats["follow_up"]),
                    "Disallowed unresolved exits")
        results["D"] = len(d["outcomes"])
    results["paper_cycles"] = check_ledger(root/"data/paper.sqlite")
    return results


if __name__ == "__main__":
    print(json.dumps(verify()))
