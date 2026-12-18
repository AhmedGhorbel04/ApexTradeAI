"""Atomic simulated spot portfolio with two decisions per closed minute."""
import hashlib
import json
import math
import sqlite3
import statistics
import time
import tomllib
from contextlib import closing
from dataclasses import asdict

from .guard import FEE, Intent, decide, equity, validate_market
from .market import DAY, MINUTE, PAIRS
from .storage import publish


def initial(balance):
    if not 100 <= balance <= 1_000_000:
        raise ValueError("Invalid initial balance")
    return dict(initial=balance, cash=balance, equity=balance, peak=balance, day_open=balance,
                cutoff=0, positions={}, last={}, daily_stop=False, drawdown_stop=False,
                fees=0, realized=0)


def apply(state, pair, decision, now):
    qty, price = decision.units, decision.price
    if not qty:
        return
    if not (price > 0 and math.isfinite(qty*price)):
        raise ValueError("Invalid simulated fill")
    positions = state["positions"]
    fee = abs(qty * price) * FEE
    if qty > 0:
        if pair in positions:
            raise ValueError("Duplicate position")
        positions[pair] = dict(entry=price, units=qty)
    else:
        pos = positions[pair]
        if pos["units"] + qty < 0:
            raise ValueError("Negative position")
        state["realized"] += -qty * (price*(1-FEE) - pos["entry"]*(1+FEE))
        pos["units"] += qty
        if pos["units"] == 0:
            del positions[pair]
    state["cash"] -= qty * price + fee
    state["fees"] += fee
    state["last"][pair] = now
    if state["cash"] < 0:
        raise ValueError("Negative cash")


def reconcile(state):
    if (type(state["daily_stop"]) is not bool or type(state["drawdown_stop"]) is not bool
            or state["peak"] < max(state["day_open"],state["initial"])
            or (state["equity"] <= state["day_open"]*0.99 and not state["daily_stop"])
            or (state["equity"] <= state["peak"]*0.95 and not state["drawdown_stop"])
            or not set(state["last"]).issubset(PAIRS)
            or not set(state["positions"]).issubset(state["last"])
            or any(type(ms) is not int or ms <= 0 or ms > state["cutoff"]+90000
                   for ms in state["last"].values())):
        raise ValueError("Invalid risk state")
    if (not set(state["positions"]).issubset(PAIRS)
            or min(state["peak"],state["initial"],state["day_open"],state["equity"]) <= 0
            or state["peak"] < state["equity"] or state["fees"] < 0
            or not all(math.isfinite(state[k]) for k in ("initial","peak","day_open","equity","fees","cash"))):
        raise ValueError("Invalid ledger")
    cost = sum(p["units"] * p["entry"] * (1+FEE) for p in state["positions"].values())
    if (not math.isclose(state["initial"] + state["realized"], state["cash"] + cost,
                         rel_tol=1e-10, abs_tol=1e-7) or state["cash"] < 0
            or any(p["units"] <= 0 or p["entry"] <= 0 for p in state["positions"].values())):
        raise ValueError("Portfolio does not reconcile")


def execution(cutoff,pair,order,state):
    """A partial liquidation leaves inventory, never a standing order."""
    remaining = state["positions"].get(pair,{}).get("units",0)
    if order.units>0:
        status = "entered"
    elif order.units<0:
        status = "reduced" if remaining else "closed"
    elif order.reason in ("hold","cash"):
        status = "no_action"
    else:
        status = "vetoed"
    return dict(id=f"{cutoff}/{pair}",status=status,remaining_units=remaining,
                time_in_force="IOC" if order.units else None,pending=False)


def mark(state, quotes):
    value = state["equity"] = equity(state, quotes)
    state["peak"] = max(state["peak"], value)
    state["daily_stop"] |= value <= state["day_open"] * 0.99
    state["drawdown_stop"] |= value <= state["peak"] * 0.95


def fingerprint(t, raw, audit):
    return hashlib.sha256(f"{t}\n{raw}\n{audit}".encode()).hexdigest()


def verify_tail(db, head):
    prior = db.execute("SELECT t,state,audit FROM cycles ORDER BY t DESC LIMIT 1").fetchone()
    sealed = db.execute("SELECT t,checksum FROM fingerprints ORDER BY t DESC LIMIT 1").fetchone()
    if sealed:
        if not prior or sealed != (prior[0], fingerprint(*prior)):
            raise ValueError("Ledger fingerprint mismatch")
    elif (head and "checksum" in head) or (prior and "integrity_version" in json.loads(prior[1])):
        raise ValueError("Missing ledger fingerprints")
    if head and "checksum" in head:
        anchored = db.execute("SELECT t,state,audit FROM cycles WHERE t=?", (head["cutoff"],)).fetchone()
        if not anchored or fingerprint(*anchored) != head["checksum"]:
            raise ValueError("Ledger checkpoint mismatch")
    return prior


def step(storage, snapshot, intents, vol, now, balance):
    from .continuity import valid_path
    storage.admit()
    halt = storage.data / "HALT"
    quotes = validate_market(snapshot, now)
    cutoff = snapshot["cutoff_ms"]
    path = valid_path(storage.data / "paper.sqlite")
    marker = valid_path(storage.data / "paper-head.json")
    if (set(vol)!=set(PAIRS) or any(type(v) not in (float,int) or not math.isfinite(v)
                                      or v<0 for v in vol.values()) or set(intents)-set(PAIRS)):
        raise ValueError("Unexpected proposal inputs")
    head = json.loads(marker.read_text()) if marker.exists() else None
    if head and not path.is_file():
        raise ValueError("Missing paper ledger")
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS cycles(t INTEGER PRIMARY KEY, state TEXT, audit TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS fingerprints(t INTEGER PRIMARY KEY, checksum TEXT NOT NULL)")
        prior = verify_tail(db, head)
        state = json.loads(prior[1]) if prior else initial(balance)
        if ((prior and state["cutoff"] != prior[0]) or
                (head and (head["cutoff"] > state["cutoff"] or head["initial"] != state["initial"]))):
            raise ValueError("Stale or mismatched ledger")
        reconcile(state)
        if state["cutoff"] == cutoff:
            if "integrity_version" in state and (not head or head["cutoff"]!=cutoff):
                # A crash can occur between the durable SQLite commit and the file rename.
                publish(marker,json.dumps(dict(initial=state["initial"],cutoff=cutoff,
                                               checksum=fingerprint(*prior))).encode())
            return dict(duplicate=True, equity=state["equity"])
        if state["cutoff"] > cutoff:
            raise ValueError("Out of order")
        if cutoff // DAY != state["cutoff"] // DAY:
            state.update(day_open=state["equity"], daily_stop=False)
        events = {}
        for pair in PAIRS:
            mark(state, quotes)
            intent = intents.get(pair, Intent())
            order = decide(state, pair, quotes, intent, vol[pair], now, halt.exists())
            if order.units and halt.exists():
                raise ValueError("Halted during decision")
            apply(state, pair, order, now)
            events[pair] = dict(intent=asdict(intent), order=asdict(order), quote=asdict(quotes[pair]),
                                regime=snapshot["pairs"][pair].get("regime"),
                                volatility_band=snapshot["pairs"][pair].get("volatility"),
                                execution=execution(cutoff,pair,order,state),
                                volatility=vol[pair], fee=abs(order.price * order.units)*FEE)
        mark(state, quotes)
        state.update(cutoff=cutoff, integrity_version=1, daily_pnl=state["equity"]-state["day_open"],
                     pnl=state["equity"]-state["initial"], drawdown=1-state["equity"]/state["peak"])
        reconcile(state)
        if halt.exists() and any(e["order"]["units"] for e in events.values()):
            raise ValueError("Halted before commit")
        row = (cutoff, json.dumps(state, allow_nan=False), json.dumps(events, allow_nan=False))
        checksum = fingerprint(*row)
        db.execute("INSERT INTO cycles VALUES(?,?,?)", row)
        db.execute("INSERT INTO fingerprints VALUES(?,?)", (cutoff,checksum))
    publish(marker,json.dumps(dict(initial=state["initial"],cutoff=cutoff,checksum=checksum)).encode())
    return dict(equity=state["equity"], pnl=state["pnl"], drawdown=state["drawdown"],
                execution={k:v["execution"] for k,v in events.items()},
                positions=len(state["positions"]), decisions={k:v["order"]["reason"] for k,v in events.items()})


def cycle(history, result):
    stop = result["cutoff_ms"]
    vol = {}
    for pair in PAIRS:
        rows = history.bars(pair, stop-61*MINUTE, stop)
        if len(rows) != 61:
            raise ValueError("Insufficient history")
        vol[pair] = statistics.stdev(b[4]/a[4]-1 for a,b in zip(rows, rows[1:]))
    config = tomllib.loads((history.storage.root / "configs/paper.toml").read_text())
    return step(history.storage, result, {}, vol, time.time_ns() // 1000000, config["initial_usdt"])
