# GitHub research and decisions

Snapshot 2026-12-17 UTC. All 41 requested repositories resolved through GitHub REST repository and README endpoints, none archived or disabled. LightGBM, PySR and PyPortfolioOpt links use canonical owners after redirects. Last push (month-day in 2026 except HFTBacktest, **2025-12-23**) indicates activity, not support quality. License IDs are GitHub classifications. NOASSERTION requires manual review. No commercial API or hosting is required for selected functions.

Documentation screen D/I counts README mentions of documentation or docs links and install or quickstart terms. These measure discoverability only. Zero merits further review. Python column gives the latest PyPI release and declared Python bounds, None means unspecified. A question mark flags no apparent compatible or universal Windows wheel. Checked PyPI release vulnerability lists (zero listed at inspection), not every transitive dependency or repository script. Ollama metadata covers its Python client only. No deferred tool is cleared for installation. Recheck license text, maintenance, advisories, wheel resolution and actual resource use before adopting any candidate.

L means lightweight integration, M requires a separate dependency or evaluation, H indicates high resource, service or integration risk. Estimates and acceptance metrics below are prospective. Measured results belong in BENCHMARKS.md.

| Source | Push | License | D/I | PyPI / Python | Integration cost and decision |
|---|---|---|---|---|---|
| [ml4t/skills](https://github.com/ml4t/skills) | 12-16 | Apache-2.0 | 0/23 | — | L / Select two conceptual validation guides. No library required. Check leakage tests. |
| [agiprolabs/claude-trading-skills](https://github.com/agiprolabs/claude-trading-skills) | 09-03 | MIT | 6/22 | — | M / Skip Claude-oriented cointegration and correlation helpers. API and copy-trading scope adds risk. |
| [reddygopalkrishna/trading-skills](https://github.com/reddygopalkrishna/trading-skills) | 11-16 | NOASSERTION | 2/4 | — | M / Skip broker and equity workflows. Resolve license before redistribution. |
| [mphinance/alpha-skills](https://github.com/mphinance/alpha-skills) | 11-12 | MIT | 3/3 | — | M / Skip general plugin kit. Discord and publication integrations are unnecessary. |
| [LLMQuant/awesome-trading-agents](https://github.com/LLMQuant/awesome-trading-agents) | 11-28 | CC0-1.0 | 1/0 | — | L / Bibliography only. Evaluate linked agents separately before trusting code. |
| [ccxt/ccxt](https://github.com/ccxt/ccxt) | 12-17 | MIT | 285/16 | 4.5.98 >=3.10 | L / Adopt one rate-limited public spot adapter. Measure latency and missing bars. Exclude private endpoints. |
| [freqtrade/freqtrade](https://github.com/freqtrade/freqtrade) | 12-17 | GPL-3.0 | 15/14 | 2026.11 >=3.12 | H / Freqtrade dry-run and FreqAI retraining merit isolated comparison after cost tests. Live routes, strategy imports and larger dependencies complicate independent veto and native Windows. Compare replay parity and RSS first. |
| [nautechsystems/nautilus_trader](https://github.com/nautechsystems/nautilus_trader) | 12-17 | LGPL-3.0 | 54/65 | 1.231.0 <3.15,>=3.12 | H / Native event engine. Test only if order-level data improves fill error. Avoid execution gateways. |
| [nkaz001/hftbacktest](https://github.com/nkaz001/hftbacktest) | 2025-12-23 | MIT | 34/3 | 2.4.4 >=3.11 | H / Tick replay needs historical depth and queue assumptions. No suitable feed yet. |
| [online-ml/river](https://github.com/online-ml/river) | 12-17 | BSD-3-Clause | 5/10 | 0.27.0 >=3.11 | M / Trial online drift alarms after baseline. Measure false alarms and delay. |
| [optuna/optuna](https://github.com/optuna/optuna) | 12-11 | MIT | 13/13 | 5.1.0 >=3.10 | M / Budgeted search after fixed grids. Limit trials and validation reuse. |
| [microsoft/qlib](https://github.com/microsoft/qlib) | 12-09 | MIT | 51/38 | 0.9.7 >=3.8.0 ? | H / Windows wheel uncertain, equity data conventions. Avoid parallel research stack. |
| [dmlc/xgboost](https://github.com/dmlc/xgboost) | 12-17 | Apache-2.0 | 8/0 | 3.4.1 >=3.12 | M / CPU trees. Gate on out-of-sample calibration per fit second. |
| [lightgbm-org/LightGBM](https://github.com/lightgbm-org/LightGBM) | 12-16 | MIT | 22/2 | 4.7.0 >=3.10 | M / Fast histogram trees. Compare against one tree library at a time, cap threads. |
| [catboost/catboost](https://github.com/catboost/catboost) | 12-17 | Apache-2.0 | 24/7 | 1.2.10 None | M / Categorical boosting. Few categorical inputs justify extra binary size. |
| [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn) | 12-17 | BSD-3-Clause | 5/10 | 1.10.0 >=3.12 | M / First candidate for logistic regression and forest. Benchmark Brier loss against prevalence. |
| [pytorch/pytorch](https://github.com/pytorch/pytorch) | 12-17 | NOASSERTION | 19/48 | 2.16.0 >=3.11 | H / Defer tensors, recurrent nets and transformers. GPU headroom limited, prohibit untrusted model loads. |
| [astroautomata/PySR](https://github.com/astroautomata/PySR) | 12-07 | Apache-2.0 | 2/15 | 2.7.3 >=3.10 | H / Symbolic regression needs Julia, runtime downloads and expression safety checks. Cap complexity. |
| [DEAP/deap](https://github.com/DEAP/deap) | 04-17 | LGPL-3.0 | 10/10 | 1.4.4 None | M / Evolutionary search multiplies trials. Compare corrected validation results per CPU minute. |
| [DLR-RM/stable-baselines3](https://github.com/DLR-RM/stable-baselines3) | 12-11 | MIT | 32/12 | 2.9.2 >=3.10 | H / PPO, DQN and SAC require Torch and audited simulators. Gate on net drawdown-adjusted results. |
| [AI4Finance-Foundation/FinRL](https://github.com/AI4Finance-Foundation/FinRL) | 12-15 | MIT | 12/9 | 0.3.7 >=3.7 | H / Finance RL examples bring provider and environment assumptions. Keep offline. |
| [jakobrunge/tigramite](https://github.com/jakobrunge/tigramite) | 01-14 | GPL-3.0 | 2/4 | 5.2.10.1 None | H / Causal tests require lag assumptions and correction. Measure stability across windows. |
| [blue-yonder/tsfresh](https://github.com/blue-yonder/tsfresh) | 11-30 | MIT | 10/1 | 0.21.2 >=3.9 | H / Broad feature extraction multiplies memory and tests. Require fold-local ablation. |
| [stumpy-dev/stumpy](https://github.com/stumpy-dev/stumpy) | 12-16 | NOASSERTION | 34/5 | 1.14.1 >=3.10 | M / Motif search with JIT warmup. Measure false discoveries and time cost. |
| [scikit-learn-contrib/MAPIE](https://github.com/scikit-learn-contrib/MAPIE) | 12-09 | BSD-3-Clause | 11/10 | 1.6.0 >=3.10 | M / Trial time-aware conformal intervals. Track empirical coverage under drift. |
| [mlflow/mlflow](https://github.com/mlflow/mlflow) | 12-17 | Apache-2.0 | 166/4 | 3.18.2 >=3.10 | H / Tracking service and artifact attack surface excessive. Compare audit retrieval time to DuckDB. |
| [evidentlyai/evidently](https://github.com/evidentlyai/evidently) | 09-29 | Apache-2.0 | 14/12 | 0.7.23 >=3.10 | M / Reports and drift monitoring. Compare detection latency and memory with scalar checks. |
| [ranaroussi/quantstats](https://github.com/ranaroussi/quantstats) | 11-02 | Apache-2.0 | 6/7 | 0.0.86 >=3.10 | M / Optional reports after metric parity. Check crypto annualization and dependencies. |
| [pola-rs/polars](https://github.com/pola-rs/polars) | 12-17 | MIT | 14/13 | 2.2.0 >=3.11 | M / Columnar alternative only if measured speed or RSS beats DuckDB queries. |
| [duckdb/duckdb](https://github.com/duckdb/duckdb) | 12-17 | MIT | 28/5 | 2.0.1 >=3.11.0 | L / Adopt local SQL and Zstd Parquet. Disable extension downloads. Measure read and write time. |
| [ray-project/ray](https://github.com/ray-project/ray) | 12-17 | Apache-2.0 | 21/4 | 2.61.0 >=3.10 | H / Distributed workers and ports unsuited to local RAM. Reconsider only after profiling. |
| [feast-dev/feast](https://github.com/feast-dev/feast) | 12-17 | Apache-2.0 | 90/4 | 0.69.0 >=3.11.0 | H / Online serving infrastructure unnecessary. Measure feature reuse first. |
| [ollama/ollama](https://github.com/ollama/ollama) | 12-17 | MIT | 39/9 | 0.6.5 >=3.8 | H / Local inference service and separate weight licenses. No daemon, downloads or hosted API enabled. |
| [cvxpy/cvxpy](https://github.com/cvxpy/cvxpy) | 12-15 | Apache-2.0 | 4/13 | 1.9.4 >=3.11 | M / Convex allocation, solver dependencies. Test feasibility, turnover and solve time against capped weights. |
| [dcajasn/Riskfolio-Lib](https://github.com/dcajasn/Riskfolio-Lib) | 11-04 | BSD-3-Clause | 18/6 | 7.4.1 >=3.10 | H / Broad optimization and covariance stack. Compare tail loss with simpler allocations. |
| [PyPortfolio/PyPortfolioOpt](https://github.com/PyPortfolio/PyPortfolioOpt) | 07-07 | MIT | 13/4 | 1.6.0 None | M / Constrained mean variance. Check solver failures and covariance instability against cash and parity. |
| [statsmodels/statsmodels](https://github.com/statsmodels/statsmodels) | 12-17 | BSD-3-Clause | 6/10 | 0.15.0 >=3.10 | M / Preferred future cointegration and residual diagnostics. Test corrected stationarity on independent windows. |
| [deepcharles/ruptures](https://github.com/deepcharles/ruptures) | 10-06 | BSD-2-Clause | 8/3 | 1.1.10 <3.14,>=3.9 | M / Offline change points can leak future information. Replay on expanding prefixes and measure delay. |
| [unit8co/darts](https://github.com/unit8co/darts) | 12-17 | Apache-2.0 | 8/9 | 0.48.1 >=3.11 | H / Broad forecasting adapters. Compare forecast error and memory with single baselines first. |
| [Nixtla/neuralforecast](https://github.com/Nixtla/neuralforecast) | 12-17 | Apache-2.0 | 13/8 | 3.4.1 >=3.11 | H / Torch neural forecasting. Require lower quantile loss per resource budget before use. |
| [Nixtla/statsforecast](https://github.com/Nixtla/statsforecast) | 12-16 | Apache-2.0 | 19/7 | 2.1.1 >=3.10 | M / CPU statistical forecasts with JIT. Compare walk-forward errors and cold startup. |

## Skills and security

Reviewed complete Markdown and directory trees of [two ML4T concepts](https://github.com/ml4t/skills/tree/649077d417345d1cb4ce22f32c8e45b96eec131b/concepts) at signed revision 649077d417345d1cb4ce22f32c8e45b96eec131b. No scripts, external calls, credential access, installation steps, instruction overrides or executable payloads in selected directories. Examples refer to optional Python packages. Treat thresholds as heuristics, never evidence. Installed via Codex helper under [.agents/skills](https://developers.openai.com/codex/skills/) with matching names, descriptions, LICENSE and NOTICE. Verified all four Git blobs against upstream. Codex CLI 0.178.0 format checked, discovery on next turn remains to verify. Advisory coding guidance only. Other collections received inventory screening only. No additional cybersecurity, architecture, test or performance scripts trusted.

## Operations

Use [CCXT's rate limiter](https://github.com/ccxt/ccxt/wiki/Manual#rate-limit) and [public klines](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints). [FreqAI](https://www.freqtrade.io/en/stable/freqai/) remains a benchmark candidate. Keep runtime dependency surface small. [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) depends on plan, runner and usage for private work. Unit and integration tests, import checks, lock audit, quality and secret checks can run locally. Keep hosted workflows off until zero spend and remaining minutes are verified, then consider read-only Linux CI with pinned actions, no secrets or artifacts and a short timeout.

Adopted scikit-learn 1.10.0 for single-worker CPU baselines. Reviewed package metadata including NumPy, SciPy, Narwhals, threadpoolctl, cloudpickle and joblib, locked seven extra wheel releases. Both locks passed the 32-release PyPI check. No untrusted model deserialization. Project skills were discovered on resumption.

2026-12-18 verification found the two installed ML4T skills in the session and checked 32 locked PyPI releases again. Local tests, static checks, dependency audit, environment checks and staged secret review ran without enabling a hosted workflow. Hosted CI could run those commands on a private runner allocation but no paid allowance was assumed.

The 2026-12-18 follow-up reused pinned NumPy, SciPy and scikit-learn for small recurrent and histogram boosting trials. No vendor booster or deep runtime was installed. The trials failed the evidence gate and do not establish whether any untested framework would perform better. The advisory check still covers 32 pinned releases. Coverage checks run locally with CPython monitoring.

## CPU benchmark supplement · 2026-12-19

Windows cp313 only. Scoped, hashed PyPI wheels were inspected for package identity, archive paths, executable content, licenses, release hashes and published advisories before isolated use. X used XGBoost 3.4.1 (Apache-2.0), LightGBM 4.7.0 (MIT), CatBoost 1.2.10 (Apache-2.0) and River 0.27.0 (BSD-3-Clause). Y used Torch 2.16.0 CPU (BSD-style), Gymnasium 1.4.0 and Stable Baselines3 2.9.2 (MIT). Keep license and bundled third-party notices with installed packages. No redistribution of wheels, model files or datasets. Optional roots load only via explicit process-local PYTHONPATH. No processing of setuptools startup .pth or use of bundled CLI launchers. No new network endpoints for market data. The PyPI release check cannot exclude unknown defects.

FinRL 0.3.7 wheel SHA-256 `ef16a51e2fc7d71fa73efdf565c6e91ace5b9a391ff1bdda4ccd82de2e11d8fa` was inspected statically. Empty dependency metadata conflicts with imports through trade, test and train, including Ray and stockstats. Other modules reference pyfolio, torch_geometric and ElegantRL. Incompatible with the reviewed closure. No FinRL execution or broker adapter imports. The [measured comparisons](OPPORTUNITY_RESULTS.md) do not justify adding any optional runtime to the autonomous worker.
