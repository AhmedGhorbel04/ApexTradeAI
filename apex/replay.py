"""Bounded, single-asset spot benchmark replays. Never connected to a broker."""
import hashlib
import json
import math
import statistics
from collections import Counter
from dataclasses import replace

from .market import DAY, MINUTE, PAIRS, candle
from .risk import Account, authorize
from .storage import publish
from .validation import split as fold_indices, summarize

STRATEGIES = ("cash", "hold", "sma", "momentum")


def signal(name, closes):
    if name == "cash":
        return False
    if name == "hold":
        return True
    if name == "sma":
        return closes[-1] > statistics.mean(closes)
    if name == "momentum":
        return closes[-1] > closes[-11]
    raise ValueError("Unknown benchmark")


def simulate(pair, rows, strategy, first, stop, stress=1, *, targets=None, balance=10000):
    if not 21 <= first < stop <= len(rows) or stress not in (1, 2):
        raise ValueError("Replay bounds")
    if not 0 < balance <= 10000:
        raise ValueError("Invalid simulated funding")
    account = Account(balance, 0, balance, balance)
    reasons = Counter()
    fills = []
    equity = account.cash
    drawdown = fees = turnover = exposure = 0
    returns = []
    for i in range(first, stop):
        # Latest signal bar ends one full bar before the fill interval.
        window = rows[i-21:i-1]
        target = (signal(strategy, [r[4] for r in window]) if targets is None
                  else targets.get(i-2, False))
        t, o, high, low, close, volume = rows[i]
        if t // DAY != rows[i-1][0] // DAY:
            account = replace(account, day_open=equity)
        spread = 4 * stress
        qty, reason = authorize(pair, account, t, window[-1][4], target, spread, window[-1][5])
        if qty:
            # Volume participation and fill feasibility are execution outcomes only.
            price = o * (1 + math.copysign((spread / 2 + 5 * stress) / 10000, qty))
            qty = math.copysign(min(abs(qty), volume * 0.001), qty)
            value = qty * price
            fee = abs(value) * 0.001 * stress
            if not qty or not low <= price <= high:
                reason = "unfilled"
            elif value > 0.05 * (account.cash - fee):
                reason = "gap_veto"
            else:
                account = replace(account, cash=account.cash - value - fee, units=account.units + qty,
                                  entry=price if qty > 0 else account.entry if account.units + qty else 0,
                                  last_fill=t)
                fills.append((t, qty, price, fee))
                turnover += abs(value)
                fees += fee
        reasons[reason] += 1
        new = account.cash + account.units * close
        if min(account.cash, account.units) < 0 or not math.isfinite(new) or new <= 0:
            raise ValueError("Accounting violation")
        account = replace(account, peak=max(account.peak, new))
        drawdown = max(drawdown, 1 - new / account.peak)
        exposure += account.units * close / new
        returns.append(new / equity - 1)
        equity = new
    return dict(net_marked_return=equity / balance - 1, drawdown=drawdown, fees=fees,
                turnover=turnover / balance, mean_exposure=exposure / (stop-first),
                open_units=account.units, fills=fills, reasons=dict(reasons), returns=returns)


def evaluate(pair, rows):
    rows = [candle(r) for r in rows]
    if len(rows) < 720 or any(b[0] - a[0] != MINUTE for a, b in zip(rows, rows[1:])):
        raise ValueError("Need 720 or more contiguous minute bars")
    trials = []
    for split, end in ((len(rows)//2, 3*len(rows)//4), (3*len(rows)//4, len(rows))):
        train, score = fold_indices(len(rows), split, end)
        first = score.start
        for strategy in STRATEGIES:
            for stress in (1, 2):
                result = simulate(pair, rows, strategy, first, end, stress)
                result.update(summarize(result, rows, first, end))
                result["training_eligible"] = len(train)
                result.pop("returns")
                trials.append(dict(strategy=strategy, stress=stress, prior_bars=split,
                                   start=rows[first][0], last=rows[end-1][0], **result))
    return dict(pair=pair, development_only=True, trials=trials)


def experiment(history):
    storage = history.storage
    storage.admit()
    status = json.loads((storage.data / "status.json").read_text())
    if not status["complete"]:
        raise ValueError("Incomplete historical sync")
    # Freeze the development interval on first use. Later observations remain unseen by replay.
    manifest = storage.data / "development.json"
    if not manifest.exists():
        stop = status["cutoff_ms"] - 240 * MINUTE
        publish(manifest, json.dumps({"stop": stop}).encode())
    stop = json.loads(manifest.read_text())["stop"]
    if stop > status["cutoff_ms"] - 240 * MINUTE:
        raise ValueError("Holdout boundary invalid")
    data = {pair: history.bars(pair, stop - 1200 * MINUTE, stop) for pair in PAIRS}
    if any(len(rows) != 1200 for rows in data.values()):
        raise ValueError("Incomplete development data")
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    folder = storage.root / "reports"
    folder.mkdir(exist_ok=True)
    path = folder / f"baseline-v2-{digest}.json"
    if not path.exists():
        report = dict(version=2, dataset=digest, stop_exclusive=stop,
                      results=[evaluate(pair, rows) for pair, rows in data.items()])
        publish(path, json.dumps(report, allow_nan=False).encode())
    return path.name
