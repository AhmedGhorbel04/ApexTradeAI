# Architecture and boundaries

One local Python process owns collection. CCXT supplies public spot requests. DuckDB reads partitioned Zstd Parquet. Stable market records are UTC minute-open milliseconds and OHLCV, observable only after close. Resample complete buckets only. Keep limits and recovery independent of predictions. Use a single writer with an OS lock, atomic files and bounded work. No execution plugin.

## Planned interfaces

1. Controller schedules incremental sync, quality checks, research and recovery. Storage admission precedes downloads and training. Security failures suspend work.
2. Data, book, technical and feature engines expose point-in-time windows, spread, depth and quality. Market intelligence and regime classification consume those windows. Fundamental, macro and sentiment feeds need timestamp, publication availability, deduplication and credibility checks.
3. Opportunity discovery filters point-in-time universes and ranks candidates by net edge, downside, uncertainty, cost, liquidity, regime fit, reliability, overlap and quality. An empty set is valid. Trend, reversal and volatility signals need independent false-positive measurement. Arbitrage, statistical spreads, short or borrowed legs remain isolated simulations.
4. Prediction, ensembles and uncertainty produce calibrated distributions. Discovery and optimization generate bounded hypotheses, never executable text. Meta-learning chooses validated strategies by regime. Portfolio allocation considers capped parity, variance, correlation and volatility targets, with a cash residual.
5. Backtesting and stress labs own folds, costs, baselines and unseen tests. Experience memory records immutable dataset identifiers, rejections, seeds, validation, decisions and outcomes. Champion competition requires shadow results and independent gates. Drift may trigger bounded training with atomic checkpoints, rollback and retirement.
6. The independent risk engine alone authorizes paper fills. Paper accounting requires transactional portfolio, unique orders, restart reconciliation and manual shutdown. Research and optional untrusted council responses have no execution authority.
7. Monitoring and a local dashboard report freshness, status, simulated results, experiments, risk, CPU, memory and disk. No external control surface. See PROJECT_STATE.md for implemented boundaries.

## Implemented research path

apex.market → apex.history → apex.replay with every simulated proposal evaluated by apex.risk. No model has write access to limits. apex.scanner is a separate descriptive screen. apex.statistics processes daily net returns offline only. apex.storage controls disk admission and writer exclusion. apex.archive stores immutable hourly research pages. apex.guard and apex.paper own the separate virtual account.

apex.paper persists state and both quote, intent, reason, fill, fee and volatility records in data/paper.sqlite keyed by UTC cutoff. Only a successful fresh cycle can enter the ledger. Errors suspend the cycle. Discretionary risk changes are excluded from the strategy interface.
The optional observer holds a separate maintenance lock. It reads SQLite and sealed results, writes local inspection evidence, invokes the daily backup using an exclusive backup lock, and schedules the forward comparison after its observation window.

Point histories share an atomic Parquet writer and separate directories. The collector owns universe and the observer owns context-history. A duplicate timestamp must match the first payload. Context may be used for offline measurements only.

The interactive Windows task invokes scripts/worker_service.py independently of the editor. apex.watchdog monitors both supervisor roles. apex.readiness is a separate read-only cross-check of live receipts, stored backups and fresh partitions. The observer continues its own scheduled checks. No availability report can change the allowlist. Sampled aggregate trades stay under data/aggregate-trades and have no paper execution path.

The observer checks 241 consecutive closed five-minute bars per market for volatility and dependence changes. Market breadth and positive top-quintile turnover use the intersection of three eligible cohorts and keep frozen scanner rules. L1 forecasts preserve issue, settlement and version. Each new prediction may use only settled outcomes available by issuance. The observer recomputes 30-day Brier rankings by version and regime. No observer or dashboard write access to policy.

The scheduled observer runs optional public context after publishing the core heartbeat. A separate bounded process reads allowed sources, records availability and updates a local display snapshot. Network failures remain isolated from the collector and deterministic veto.

The local database data/hypotheses.sqlite indexes exact pair, fold and declarative parameter combinations for discovery-v1, I1 and K1. Each protocol stores dataset or sealed upstream reference, metrics, status and receipt checksum. A single transaction imports verified evidence. Duplicate imports must be identical. An exact match in another protocol requires a documented experimental reason before evaluation. Equivalent expressions with different encodings require manual review. The index is rebuildable from preserved local reports and stays separate from the strategy registry.

Offline scheduling uses a fixed code allowlist with research value divided by estimated seconds among eligible jobs. M1 precedes N1 and N1 precedes O1. Other studies can proceed during a failure. The task takes the allocation lock, checks storage and one GiB free RAM, caps numeric threads and records hashed JSON in reports/quant. A sealed O1 result can restore its catalog transaction after interruption. The dashboard only reads diagnostics and flags a queue heartbeat older than 30 minutes. No external service, generated code or trade proposals.

The research scheduler reads immutable local inputs under a separate lock. T2 and T3 checkpoint each trial before catalog indexing. A retry checks the published trial and reconciles the index. A missing indexed trial blocks repeat fitting. The dashboard displays T3's final family adjustment when available. T1 reads sealed S1 outcomes only. U1 and U2 measure breadth outside the C window. They have no order interface. Manual queue ticks cannot update the independent task heartbeat.
