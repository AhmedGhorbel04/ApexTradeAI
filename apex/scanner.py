"""Triage liquid public USDT observations. Scores are descriptive, never executable."""
import json
import math
import re
import statistics
import time
import tomllib
from collections import Counter
from dataclasses import dataclass

from .market import Quote
from .storage import publish


@dataclass(frozen=True)
class Filters:
    min_volume_usdt: int = 1_000_000
    min_depth_usdt: int = 100
    max_spread_bps: int = 15
    max_range: float = 0.4
    min_move: float = 0.01
    fee_bps: int = 10
    slippage_bps: int = 5
    max_results: int = 20
    refresh_seconds: int = 300

    def __post_init__(self):
        if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in vars(self).values()):
            raise ValueError("Invalid scanner setting")
        if type(self.max_results) is not int or self.max_results > 100 or not 300 <= self.refresh_seconds <= 900:
            raise ValueError("Invalid scanner bounds")


def observe(row, now, cfg):
    end = row["closeTime"]
    if not (0 <= now - end <= 90_000 and abs(end - row["openTime"] - 86400000) <= 60000):
        return None
    price, start, low, high, volume = (float(row[k]) for k in
                                       ("lastPrice", "openPrice", "lowPrice", "highPrice", "quoteVolume"))
    if not (0 < low <= min(price, start) <= max(price, start) <= high
            and all(map(math.isfinite, (price, start, low, high, volume)))):
        return None
    quote = Quote(end, *(float(row[k]) for k in ("bidPrice", "askPrice", "bidQty", "askQty")))
    depth = min(quote.bid * quote.bid_qty, quote.ask * quote.ask_qty)
    width = (high - low) / start
    if (not math.isfinite(depth) or depth < cfg.min_depth_usdt or volume < cfg.min_volume_usdt
            or quote.spread_bps > cfg.max_spread_bps or width > cfg.max_range
            or not quote.bid * 0.99 <= price <= quote.ask * 1.01):
        return None
    return dict(price=price, move=price / start - 1, width=width, depth=depth,
                volume=volume, spread=quote.spread_bps, end=end)


def scan(rows, now, cfg, previous=None):
    if not isinstance(rows, list) or not 0 < len(rows) <= 20000:
        raise ValueError("Unexpected market snapshot")
    names = Counter(r.get("symbol") for r in rows if isinstance(r, dict) and isinstance(r.get("symbol"), str))
    universe = {}
    for row in rows:
        name = row.get("symbol") if isinstance(row, dict) else None
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Z0-9]{2,20}USDT", name)
                or names[name] != 1 or name.endswith(("UPUSDT", "DOWNUSDT", "BULLUSDT", "BEARUSDT"))):
            continue
        try:
            obs = observe(row, now, cfg)
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if obs:
            universe[name] = obs
    benchmark = statistics.median(x["move"] for x in universe.values()) if universe else 0
    ranked = []
    for name, obs in universe.items():
        old = (previous or {}).get(name)
        if old and 60_000 <= obs["end"] - old["end"] <= 1_800_000:
            for key in ("price", "depth", "volume", "width"):
                if old[key] > 0:
                    obs[key + "_change"] = obs[key] / old[key] - 1
        cost = (2 * (cfg.fee_bps + cfg.slippage_bps) + obs["spread"]) / 10000
        relative = obs["move"] - benchmark
        margin = min(relative, obs["move"]) - cost
        if margin <= cfg.min_move:
            continue
        liquidity = min(1.0, math.sqrt(obs["depth"] / (cfg.min_depth_usdt * 10)))
        # Historical move relative to range. No estimated future return is implied.
        score = margin * liquidity / max(obs["width"], 0.001)
        ranked.append(dict(symbol=name, score=score, relative=relative, cost_proxy=cost))
    ranked.sort(key=lambda r: (-r["score"], r["symbol"]))
    return dict(observed_ms=now, received=len(rows), eligible=len(universe), universe=universe,
                watchlist=ranked[:cfg.max_results], research_only=True)


def refresh(storage, source):
    cfg = Filters(**tomllib.loads((storage.root / "configs/scanner.toml").read_text()))
    path = storage.data / "scanner.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    age = time.time() * 1000 - old.get("observed_ms", 0)
    cached = 0 <= age < cfg.refresh_seconds * 1000 and old.get("filters") == vars(cfg)
    if cached:
        result = old
    else:
        storage.admit()
        rows = source.tickers()
        result = scan(rows, time.time_ns() // 1_000_000, cfg, old.get("universe"))
        result["filters"] = vars(cfg)
        from .universe import archive
        archive(storage, result)
        publish(path, json.dumps(result, allow_nan=False).encode())
    return {k: result[k] for k in ("observed_ms", "received", "eligible", "research_only")} | {
        "cached": cached, "watchlist_count": len(result["watchlist"])}
