"""Read-only Binance spot endpoints. Times are UTC milliseconds."""
import math
import time
from dataclasses import dataclass

import ccxt

MINUTE = 60_000
DAY = 1440 * MINUTE
PAIRS = ("BTC/USDT", "ETH/USDT")


def symbol(pair):
    if pair not in PAIRS:
        raise ValueError("Unsupported pair")
    return pair.replace("/", "")


def candle(raw):
    t, o, h, low, c, v = raw[:6]
    if type(t) is not int or t <= 0 or t % MINUTE:
        raise ValueError("Invalid open time")
    values = (o, h, low, c, v)
    if any(type(x) not in (str, float, int) for x in values):
        raise ValueError("Invalid number")
    o, h, low, c, v = map(float, values)
    if not (all(map(math.isfinite, (o, h, low, c, v))) and v >= 0
            and 0 < low <= min(o, c) <= max(o, c) <= h):
        raise ValueError("Invalid OHLCV")
    return t, o, h, low, c, v


@dataclass(frozen=True)
class Quote:
    observed_ms: int
    bid: float
    ask: float
    bid_qty: float
    ask_qty: float

    def __post_init__(self):
        if (type(self.observed_ms) is not int or self.observed_ms<0 or
                not all(type(x) in (int,float) and 0<x<1e12
                        for x in (self.bid,self.ask,self.bid_qty,self.ask_qty)) or self.bid>self.ask):
            raise ValueError("Invalid quote")

    @property
    def spread_bps(self):
        return 20_000 * (self.ask - self.bid) / (self.ask + self.bid)


class Spot:
    def __init__(self, storage=None):
        self.storage = storage
        self._exchange = ccxt.binance({"enableRateLimit": True, "timeout": 10000})
        self._exchange.urls["api"]["public"] = "https://data-api.binance.vision/api/v3"
        self._exchange.session.trust_env = False
        self.retry_after = 0.0

    def throttle(self, seconds=0):
        if self.storage is None:
            return
        from .storage import publish
        from .continuity import valid_path
        path = valid_path(self.storage.data/"spot-retry-until")
        def deadline():
            if not path.exists():
                return 0
            if path.stat().st_size>32:
                raise ValueError("Invalid retry deadline")
            value = float(path.read_text())
            if not math.isfinite(value) or value<=0:
                raise ValueError("Invalid retry deadline")
            return value
        if seconds:
            with self.storage.lock("throttle"):
                publish(path,str(max(deadline(),time.time()+seconds)).encode())
        elif time.time()<deadline():
            raise ccxt.RateLimitExceeded("Persistent pause")

    def _get(self, method, params):
        if time.monotonic() < self.retry_after:
            raise ccxt.RateLimitExceeded("Paused")
        for delay in (1, 2, None):
            self.throttle()
            try:
                return method(params)
            except (ccxt.RateLimitExceeded, ccxt.DDoSProtection):
                headers = self._exchange.last_response_headers or {}
                seconds = str(next((v for k,v in headers.items() if k.lower()=="retry-after"),"")).strip()
                pause = 300
                if seconds.isascii() and seconds.isdigit() and len(seconds)<=12:
                    pause = max(pause,int(seconds))
                elif seconds and len(seconds)<=128:
                    from email.utils import parsedate_to_datetime
                    try:
                        date = parsedate_to_datetime(seconds)
                        if date.tzinfo is not None:
                            pause = max(pause,math.ceil(date.timestamp()-time.time()))
                    except (TypeError,ValueError,OverflowError,OSError):
                        pause = 300
                self.retry_after = time.monotonic()+pause
                self.throttle(pause)
                raise
            except ccxt.NetworkError:
                if delay is None:
                    raise
                time.sleep(delay)

    def cutoff(self):
        ts = self._get(self._exchange.publicGetTime, {})["serverTime"]
        if type(ts) is not int or abs(ts - time.time() * 1000) > 10000:
            raise ValueError("Exchange clock mismatch")
        return (ts - 2000) // MINUTE * MINUTE

    def candles(self, pair, start, stop):
        params = dict(symbol=symbol(pair), interval="1m", startTime=start, endTime=stop - 1,
                      limit=(stop - start) // MINUTE)
        rows = self._get(self._exchange.publicGetKlines, params)
        if not isinstance(rows, list) or len(rows) > 1000:
            raise ValueError("Unexpected klines")
        for row in rows:
            if row[6] != row[0] + MINUTE - 1:
                raise ValueError("Wrong bar duration")
        return rows

    def hourly(self, pair, start, count):
        if start % 3600000 or not 1 <= count <= 500:
            raise ValueError("Invalid hourly request")
        rows = self._get(self._exchange.publicGetKlines, dict(
            symbol=symbol(pair), interval="1h", startTime=start,
            endTime=start + count * 3600000 - 1, limit=count))
        if any(row[6] != row[0] + 3599999 for row in rows):
            raise ValueError("Invalid hourly close")
        return rows

    def reference(self, pair, start, minutes):
        interval = {5: "5m", 15: "15m", 60: "1h", 240: "4h", 1440: "1d"}[minutes]
        if start % (minutes * MINUTE):
            raise ValueError("Unaligned reference")
        end = start + minutes * MINUTE - 1
        rows = self._get(self._exchange.publicGetKlines, dict(
            symbol=symbol(pair), interval=interval, startTime=start, endTime=end, limit=1))
        if len(rows) != 1 or rows[0][0] != start or rows[0][6] != end:
            raise ValueError("Reference missing")
        return candle(rows[0])

    def depth(self, pair):
        return self._get(self._exchange.publicGetDepth, {"symbol":symbol(pair),"limit":10})

    def aggregates(self,pair,start,stop):
        if not 0<stop-start<=MINUTE:
            raise ValueError("Invalid aggregate window")
        return self._get(self._exchange.publicGetAggTrades,dict(
            symbol=symbol(pair),startTime=start,endTime=stop-1,limit=1000))

    def tickers(self):
        return self._get(self._exchange.publicGetTicker24hr, {})

    def triangle_quotes(self):
        return self._get(self._exchange.publicGetTickerBookTicker,
                         {"symbols":'["BTCUSDT","ETHBTC","ETHUSDT"]'})

    def quote(self, pair):
        before = time.time_ns() // 1_000_000
        raw = self._get(self._exchange.publicGetTickerBookTicker, {"symbol": symbol(pair)})
        if raw["symbol"] != symbol(pair) or time.time_ns() // 1_000_000 - before > 5000:
            raise ValueError("Quote delayed or mismatched")
        return Quote(before, *(float(raw[k]) for k in ("bidPrice", "askPrice", "bidQty", "askQty")))
