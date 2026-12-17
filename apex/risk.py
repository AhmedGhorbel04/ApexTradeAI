"""Independent, immutable constraints for single-asset historical simulation only."""
import math
from dataclasses import dataclass

from .market import MINUTE, PAIRS


@dataclass(frozen=True)
class Account:
    cash: float
    units: float
    peak: float
    day_open: float
    entry: float = 0
    last_fill: int = 0


def authorize(pair, state, timestamp, mark, target, spread_bps, volume, halted=False):
    """Return approved signed base units and a reason. No order side effects."""
    if halted or pair not in PAIRS:
        return 0, "halt"
    if (type(timestamp) is not int or timestamp <= state.last_fill or timestamp % MINUTE
            or type(target) is not bool):
        return 0, "invalid"
    if not all(math.isfinite(v) and v >= 0 for v in (*vars(state).values(), mark, spread_bps, volume)):
        return 0, "invalid"
    if min(mark, state.peak, state.day_open) <= 0 or bool(state.units) != bool(state.entry):
        return 0, "invalid"
    equity = state.cash + state.units * mark
    if not math.isfinite(equity) or equity <= 0:
        return 0, "invalid"
    if spread_bps > 15 or volume * mark < 10000:
        return 0, "liquidity"
    breach = equity <= state.peak * 0.95 or equity <= state.day_open * 0.99
    stop = state.units and mark <= state.entry * 0.98
    if state.units:
        if breach or stop or not target:
            return -min(state.units, volume * 0.001), "exit"
        return 0, "hold"
    if breach or not target:
        return 0, "loss" if breach else "cash"
    if state.last_fill and timestamp - state.last_fill < 30 * MINUTE:
        return 0, "cooldown"
    # Leave a buffer below 5% for adverse price moves and fees.
    return min(0.049 * equity / mark, 0.001 * volume), "entry"
