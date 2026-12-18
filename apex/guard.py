"""Hard policy for paper simulation. No mutable risk settings in strategy output."""
import math
from dataclasses import dataclass

from .market import MINUTE, PAIRS, Quote

# No challenger has qualified. Changes require independently reviewed source.
APPROVED = frozenset()
FEE = 0.001
SLIP = 0.0005


@dataclass(frozen=True)
class Intent:
    strategy: str = "cash"
    confidence: float = 0.0
    uncertainty: float = 1.0


@dataclass(frozen=True)
class Decision:
    reason: str
    units: float = 0
    price: float = 0


def validate_market(snapshot, now):
    cutoff = snapshot["cutoff_ms"]
    if (snapshot["complete"] is not True or type(cutoff) is not int or type(now) is not int
            or cutoff<=0 or cutoff % MINUTE
            or not 0 <= now-cutoff <= 90000 or set(snapshot["pairs"]) != set(PAIRS)):
        raise ValueError("Incomplete or stale market")
    quotes = {}
    for pair in PAIRS:
        item = snapshot["pairs"][pair]
        q = Quote(**item["quote"])
        if (item["complete"] is not True or type(q.observed_ms) is not int
                or not cutoff <= q.observed_ms <= now or now-q.observed_ms > 15000
                or not all(0 < x < 1e12 for x in (q.bid, q.ask, q.bid_qty, q.ask_qty))):
            raise ValueError("Invalid or stale quote")
        quotes[pair] = q
    return quotes


def equity(state, quotes):
    return state["cash"] + sum(p["units"] * quotes[k].bid for k, p in state["positions"].items())


def decide(state, pair, quotes, intent, volatility, now, halted):
    if halted or pair not in PAIRS:
        return Decision("halt")
    q = quotes[pair]
    value = equity(state, quotes)
    pos = state["positions"].get(pair)
    if (not math.isfinite(value) or value <= 0 or state["cash"] < 0
            or not math.isfinite(volatility) or volatility < 0):
        return Decision("invalid")
    if q.spread_bps > 15 or min(q.bid*q.bid_qty, q.ask*q.ask_qty) < 1000:
        return Decision("liquidity")
    # Treat both crypto assets as correlated even if no estimate is available.
    exposure = value - state["cash"]
    loss = state["daily_stop"] or state["drawdown_stop"]
    if pos:
        if (loss or intent.strategy not in APPROVED or q.bid <= pos["entry"] * 0.98
                or exposure > value * 0.075 or pos["units"] * q.bid > value * 0.05):
            return Decision("exit", -min(pos["units"], q.bid_qty * 0.05), q.bid * (1-SLIP))
        return Decision("hold")
    if loss:
        return Decision("loss")
    if intent.strategy == "cash":
        return Decision("cash")
    if intent.strategy not in APPROVED:
        return Decision("unapproved")
    if (type(intent.confidence) not in (float,int) or type(intent.uncertainty) not in (float,int)
            or not (0.65 <= intent.confidence <= 1 and 0 <= intent.uncertainty <= 0.2)):
        return Decision("uncertain")
    if now - state["last"].get(pair, 0) < 30*MINUTE:
        return Decision("cooldown")
    if len(state["positions"]) >= 2:
        return Decision("capacity")
    price = q.ask * (1+SLIP)
    size = min(0.049 * value * min(1, 0.003 / max(0.003, volatility)),
               0.074*value - exposure, state["cash"]/(1+FEE), 0.05*q.ask_qty*price)
    if size < 10:
        return Decision("capacity")
    return Decision("entry", size/price, price)
