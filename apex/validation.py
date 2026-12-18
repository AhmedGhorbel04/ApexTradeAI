"""Descriptive development statistics. These do not authorize model selection."""
import math
import statistics


def split(n, boundary, stop, horizon=1, gap=21):
    """Return training and scoring indices, removing labels crossing the boundary."""
    if not (1 <= horizon < boundary and gap >= horizon and boundary + gap < stop <= n):
        raise ValueError("Invalid fold")
    return range(boundary - horizon), range(boundary + gap, stop)


def require_resolution(size,draws):
    """Require at least ten attainable tail ranks at the first Holm boundary."""
    if (type(size) is not int or type(draws) is not int or size<1
            or draws+1 < 200*size):
        raise ValueError("Inadequate Monte Carlo resolution for family size")


def holm(p_values):
    """Holm adjusted p-values. Input must include all attempted hypotheses."""
    if not p_values or not all(math.isfinite(p) and 0 <= p <= 1 for p in p_values):
        raise ValueError("Invalid p-values")
    adjusted = [0.0] * len(p_values)
    maximum = 0
    for index, key in enumerate(sorted(range(len(p_values)), key=p_values.__getitem__)):
        maximum = max(maximum, (len(p_values) - index) * p_values[key])
        adjusted[key] = min(1.0, maximum)
    return adjusted


def summarize(simulation, rows, first, stop):
    """Unannualized minute returns. A partial exit does not close a round trip."""
    changes = simulation["returns"]
    mean = statistics.mean(changes)
    volatility = statistics.stdev(changes)
    downside = math.sqrt(statistics.mean(min(0, r)**2 for r in changes))
    cash_flow = units = 0.0
    closed = []
    for _, qty, price, fee in simulation["fills"]:
        units += qty
        cash_flow -= qty * price + fee
        if units == 0:
            closed.append(cash_flow)
            cash_flow = 0
    gains = sum(max(0, pnl) for pnl in closed)
    losses = sum(max(0, -pnl) for pnl in closed)
    return dict(sharpe_minute=mean / volatility if volatility else None,
                sortino_minute=mean / downside if downside else None,
                completed_trades=len(closed), realized_pnl=sum(closed),
                win_rate=sum(v > 0 for v in closed) / len(closed) if closed else None,
                average_pnl=statistics.mean(closed) if closed else None,
                profit_factor=gains / losses if losses else None,
                fills_per_hour=60 * len(simulation["fills"]) / len(changes),
                passive_price_change=rows[stop-1][4] / rows[first][1] - 1)
