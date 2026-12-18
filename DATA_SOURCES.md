# Market data

CCXT Binance public spot adapter at https://data-api.binance.vision/api/v3 reads time, klines and ticker/bookTicker. BTCUSDT and ETHUSDT. No authentication. A minute is keyed by UTC open milliseconds. Require alignment, finite positive prices, valid extremes, nonnegative base volume, consistent duplicates and the entire requested range. Never fill gaps with invented candles. A two-second safety lag excludes forming bars. Reject server drift above ten seconds. Quote time is local request start, not an exchange event timestamp. Top of book alone cannot reconstruct fills.

Daily Zstd Parquet partitions contain t, o, h, l, c, v. History.bars reads half-open ranges, grouping by UTC buckets of 1, 5, 15, 60, 240 or 1440 minutes. Call after successful sync. Default backfill 1440 minutes per pair. At most 500 rows per request, six pages per pair per cycle, fewer under disk pressure. One rate-limited adapter, two transient retries, minimum five-minute in-process pause on throttling. On reconnect, recheck anchored history and fill missing ranges.

No pre-collection depth history, continuous trade tape, global dominance, derivatives, liquidations, on-chain data or broad news coverage. Venue restrictions and outages can interrupt collection. Never route around restrictions.

The scanner reads public ticker/24hr once per refresh, using a single bulk request and a five-minute local TTL by default. data/scanner.json holds only the latest screened universe and watchlist. closeTime bounds freshness of the rolling statistics, not necessarily the last trade. Avoid historical inference from this survivor set. Rolling turnover, depth, price and range changes compare nearby observations. Turnover change is not interval trade volume.

Verify samples one native kline for each of 5m, 15m, 1h, 4h and 1d per pair at UTC midnight. Require exact open time and OHLC, volume within relative tolerance 1e-10 or absolute 1e-8. Only daily minute data and digests persist. The exchange serves both feeds, so this checks aggregation, not independent price provenance.

Study A uses 36 public hourly kline pages of 480 bars under data/hourly, separate from minute partitions. Each completed page has daily checksums. No held-out observations are passed into development scoring. Use backfill to resume or recheck the fixed 360-day interval.

archive-b collects the preceding 360 days in separate hourly pages. features uses aligned closed hourly returns, six and 24-hour trend, EMA gap, RSI fraction, volume, ATR, close-weighted VWAP proxy, relative strength and rolling correlation. Regime thresholds are heuristic. The historical screen cannot reconstruct the full live universe.

context collects top ten levels per side via Binance depth and two [Federal Reserve feeds](https://www.federalreserve.gov/feeds/feeds.htm) for monetary and banking releases. First receipt determines availability. Only event fingerprints, timing, category and simple signed title word counts persist. This is one institution without independent corroboration. No FinBERT deployment, crypto news archive or historical order-book simulation. Run caches snapshots for 15 minutes. Do not use this slow sample as execution data.
data/universe/day-*.parquet preserves timestamped filtered USDT snapshots from scanner observation onward. As-of retrieval rejects later observations and expires old snapshots. This history excludes symbols that failed the contemporaneous filter.

Study D uses the separate UTC interval [2023-12-12, 2024-12-06) for 17,280 hourly BTC and ETH records. Input digest `093c77459eabab35cabe2b2e42c9b0c6461213057556979592a1612bcbe6638e`. This interval is consumed.

The five-minute observer copies recent completed snapshots from data/context.json into data/context-history/day-*.parquet. These contain ten-level depth summaries and sanitized event metadata. Data before the first retained snapshot cannot be reconstructed. Queries use collector completion time and a 15-minute book lifetime. Event tone is averaged over 24 hours by publication time only for items already observed. Missing feeds return null. Missing snapshots during outages remain missing.

The observer samples closed BTC and ETH windows at approximately five-minute intervals. data/trend-history contains daily compressed Parquet. Observation time follows feature construction. reports/operations/latest.json includes the last projection and diagnostics from the current and two prior UTC days. No observations are retroactively filled.

The observer reads three contiguous local scanner snapshots spaced 4–8 minutes apart and compares only overlapping eligible markets with fresh data. Short-term price acceleration uses log changes normalized to five minutes. Abnormal turnover refers to changes in rolling quote volume. Thin or collapsing depth and large spreads disqualify names. Median and scaled median absolute deviation reduce outlier sensitivity. Missing samples and fewer than ten overlapping names cause abstention. The display is separate from the locked C screen.

The streaming diagnostic uses 12/26 close EMAs and a nine-step signal, a 20-close population standard deviation and two-standard-deviation bands, and fourteen-period smoothed directional movement. ADX is a fraction. The first 48 bars initialize the stream. Hourly gaps invalidate the sequence.

`apex.flow` uses the [Binance spot aggregate trades endpoint](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) on the existing public data host. Buyer as maker means seller initiated. Aggregate records can combine multiple fills. Use actual receipt time for availability. Reject a partial minute, gaps, ambiguous saturation or a mismatch with stored OHLCV. This sample cannot establish historical fills or an edge.

H1 uses the existing public spot ticker/bookTicker route with a fixed three-symbol list. ETHBTC is a research cross only. Store the request and receipt clock bounds and best bid, ask and sizes under reports/H1. No continuous calls or change to the collector universe.

J1 uses [Kraken public OHLC](https://docs.kraken.com/api-reference/market-data/get-ohlc-data) through CCXT for XBTUSDT and ETHUSDT. Remove the last provisional row, zero-trade bars and non-overlapping times. Keep the wall-clock receipt and a copy of each sample in reports/J1 on D:. Kraken and Binance closes may reflect different last-trade times. No availability before receipt.
