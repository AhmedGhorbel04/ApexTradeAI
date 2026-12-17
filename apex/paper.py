"""Atomic simulated spot portfolio with two decisions per closed minute."""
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


def mark(state, quotes):
    value = state["equity"] = equity(state, quotes)
    state["peak"] = max(state["peak"], value)
    state["daily_stop"] |= value <= state["day_open"] * 0.99
    state["drawdown_stop"] |= value <= state["peak"] * 0.95


def step(storage, snapshot, intents, vol, now, balance):
    storage.admit()
    halt = storage.data / "HALT"
    quotes = validate_market(snapshot, now)
    cutoff = snapshot["cutoff_ms"]
    path = storage.data / "paper.sqlite"
    marker = storage.data / "paper-head.json"
    head = json.loads(marker.read_text()) if marker.exists() else None
    if head and not path.is_file():
        raise ValueError("Missing paper ledger")
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS cycles(t INTEGER PRIMARY KEY, state TEXT, audit TEXT)")
        prior = db.execute("SELECT state,t FROM cycles ORDER BY t DESC LIMIT 1").fetchone()
        state = json.loads(prior[0]) if prior else initial(balance)
        if ((prior and state["cutoff"] != prior[1]) or
                (head and (head["cutoff"] > state["cutoff"] or head["initial"] != state["initial"]))):
            raise ValueError("Stale or mismatched ledger")
        reconcile(state)
        if state["cutoff"] == cutoff:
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
                                volatility=vol[pair], fee=abs(order.price * order.units)*FEE)
        mark(state, quotes)
        state.update(cutoff=cutoff, daily_pnl=state["equity"]-state["day_open"],
                     pnl=state["equity"]-state["initial"], drawdown=1-state["equity"]/state["peak"])
        reconcile(state)
        if halt.exists() and any(e["order"]["units"] for e in events.values()):
            raise ValueError("Halted before commit")
        db.execute("INSERT INTO cycles VALUES(?,?,?)",
                   (cutoff, json.dumps(state, allow_nan=False), json.dumps(events, allow_nan=False)))
    publish(marker,json.dumps(dict(initial=state["initial"],cutoff=cutoff)).encode())
    return dict(equity=state["equity"], pnl=state["pnl"], drawdown=state["drawdown"],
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
