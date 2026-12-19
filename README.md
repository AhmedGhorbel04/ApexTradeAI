# ApexTrade AI

Local public spot collector, simulation and research workspace. Cash is the only approved policy. No exchange keys or real trading. Use 64-bit CPython 3.13 on Windows or CPython 3.13 or 3.14 on glibc Linux x86-64. Linux setup uses .venv-linux unless an existing Linux .venv is available. Never start two OS writers on a shared checkout.

Start with setup and test, then dashboard. The dashboard opens at http://127.0.0.1:8787/ in a browser on this machine. Use the same launcher with a command name below. Use the environment's Python for scripts/verify_results.py to check local reports and paper reconciliation. Historical research commands need the writer lock. Run them when the collector is stopped.

| Task | Windows | Linux |
|---|---|---|
| Install reviewed wheels | `scripts\apex.cmd setup` | `sh scripts/apex.sh setup` |
| Offline verification | `scripts\apex.cmd test` | `sh scripts/apex.sh test` |
| One live sync or recover gaps | `scripts\apex.cmd sync` | `sh scripts/apex.sh sync` |
| Foreground monitoring | `scripts\apex.cmd run` | `sh scripts/apex.sh run` |
| Last observation and disk | `scripts\apex.cmd status` | `sh scripts/apex.sh status` |
| Request stop from another terminal | `scripts\apex.cmd stop` | `sh scripts/apex.sh stop` |

Ctrl+C also requests shutdown. A request in progress can finish. Restart with run. A leftover marker triggers recovery logging. Status is a snapshot and a marker can outlive a process. Check timestamps. Sync returns 1 on an incomplete cycle. Repeat for large backfills. Check data source permissions for your location.

## Storage

Keep the checkout on D:/ApexTradeAI. Launchers set project-local temp and pip caches. Runtime also sets HF_HOME, TORCH_HOME, OLLAMA_MODELS and XDG_CACHE_HOME within the checkout. Source, .agents/skills, .venv and Git remain local to the checkout. No system environment changes. configs/storage.toml controls the logical data budget and free-space floor. Measured folders are data (daily Parquet and JSON state), .cache (including DuckDB spill and temporary work), reports, logs, checkpoints and models. Source and environment count against volume free space only.

Automatic cleanup covers only .cache/scratch/apex-<32 lowercase hex>.tmp after seven days, rotating compressed collector logs and disposable checkpoints/rolling/step-<12 digits>.ckpt beyond the newest three. Keep approved artifacts outside those namespaces. Market history is retained. If storage admission fails, review usage and resume after making space. See PROJECT_STATE.md for current limitations.

Use the scan command for a research-only market snapshot. Run also scans automatically. Review data/scanner.json and configs/scanner.toml. Rank uses the lesser of past move and excess over eligible median, subtracts a two-sided fee, slippage and spread proxy, then scales by top-of-book depth and daily range. No forecast, independent validation or execution is implied.

After a successful default sync, use the replay command to write a development report to reports/. The first run freezes a 1,200-minute window, excluding the latest 240 minutes and all subsequent bars. Later runs reuse the same version and dataset. These are isolated hypothetical benchmarks. No real or paper orders are submitted.

After replay, use verify to backfill the UTC day before the development end date and compare the first native candle of each supported larger timeframe per pair. This command uses the network. It records SHA-256 values under reports/ and fails if a previously verified day changes.

Use backfill to download and verify the fixed protocol A hourly archive. Repeat to resume after interruption. The study command evaluates the registered folds once and checks the saved result on subsequent calls. Results remain local in reports/study-A.json.

Paper operation uses paper for one fresh cycle, run for repeated cycles, stop for the process, halt for a persistent fill veto and resume to clear that veto. A halt leaves existing positions unchanged. Only issue resume after deliberate operator review. configs/paper.toml sets the initial virtual balance on the first cycle. Duplicate minutes never create a second transaction. The approved list is empty, so current operation holds cash.

Use archive-b for protocol B, then features for training-window diagnostics in reports/features-B.json. Setup now includes seven additional pinned CPU model wheels. Relaunch setup in older environments.
Use models after archive-b for the four training and validation reports. Results checkpoint by pair and boundary. Never load serialized third-party estimators.
Use ensemble once for protocol B evaluation. Later calls check the cached report digest. No deployment is triggered.
The registry command imports verified B results into the local research ledger. Reimports are idempotent.
Use learning for a historical drift rehearsal. Run checks one UTC day at a time after 30 fresh complete days. Generated candidates are offline only.
Use context for a cached public order-book and macro event summary. Run also refreshes this context.
council is a separate optional local research command. No model server is installed or started. The trading loop never depends on it.

Start dashboard using the launcher, then open http://127.0.0.1:8787/ on this machine. Select Start paper loop for the collector. Stop loop pauses it. Emergency halt vetoes fills until a deliberate local resume. The dashboard shows latest samples even when stopped, so check age. Refresh frequency affects only the view. A dash means unavailable, including undefined Sharpe. Keep the terminal open. Stop the loop before closing the dashboard. Check the watchdog, writer lock and supervisor journal before intervening.

Use rehearse while the collector is idle for 720 isolated synthetic-book cash checks using historical opens. Run writes one data/health.sqlite heartbeat per minute. The rolling 1,440-minute gate requires at least 95% distinct completed market and paper cycles with no manual halt. Missing minutes, including shutdowns, count against availability. See status or the dashboard for the current result. A stopped process cannot pass by waiting. The runtime requires the host and launcher to stay active.
Check the live gate with the environment Python and scripts/check_uptime.py. It requires a fresh run marker, matching committed cycles for reported successes and no current emergency halt. This is a read-only check and can run during collection.

The backup command uses SQLite online backups and a separate lock. It verifies or creates one snapshot per UTC day in checkpoints/safety. Run automatically snapshots after its first successful daily paper and health write. Each database is individually consistent. Their capture times can differ. Receipts record SHA-256, size, counts, opening balance and last paper cutoff. Keep at least three daily copies. Only verified disposable snapshots with no unexpected files are eligible for expiry.
Use forward for protocol C status. No comparative access until 2027-01-15 00:00 UTC. Missing snapshots and disappearing symbols count against the screen. Only the scheduled end permits writing reports/study-C.json and no trading authorization follows.

Start observe in another terminal for five-minute local reviews of the heartbeat, ledger, baseline results and daily backup. It writes reports/operations/latest.json, an hourly history, and first-window.json only after the rolling operational gate and checks pass. It also checks study C after the registered end. Use stop-observer to end this process. It cannot start the collector, submit orders, or clear a halt. No system service is installed.

The completed allocation study used `archive-d` then `allocation`. Keep the sealed results. Use `scripts/verify_results.py` to reconcile them locally.

Expand Model leaderboard & regime scores or Portfolio allocation experiments on the local desk. The reliability label requires a fresh matching observer report, verified backup, passing uptime and a running collector. A coverage percentage alone cannot pass it.

`tail-risk` uses already cached development pages from archive-b and writes `reports/risk-development.json`. No network, portfolio changes or holdout scoring.

The writer runs its first cycle immediately, then targets 15 seconds past each UTC minute. If an operation runs late, the scheduler avoids catch-up bursts. Real gaps and partial cycles remain in the reliability record.

## Automatic worker recovery

Launch `watch-run` and `watch-observe` in two project terminals instead of run and observe. Use the usual platform launcher. Keep dashboard in a separate terminal. An explicit launch consumes the previous stop request for its worker. The supervisor never clears HALT. Recovery preflights disk space, verifies the paper ledger if present and checks the local anchor. Unexpected nonzero exits retry after 10, 60 and 300 seconds. A run lasting 30 minutes resets the retry count. Clean exit, stop, emergency halt, failed preflight or exhausted retries end supervision. Check data/supervise-run.json and data/supervise-observe.json for the last 64 events each.

The regular stop and stop-observer commands shut down the respective supervised workers. Start on the dashboard launches a supervised collector. After a deliberate stop it requires a recorded clean exit and a passing ledger check. Review a blocked or exhausted supervisor locally. Use the launchers to restore supervision after an intentional stop or reboot. No operating system service is installed.

Expand Trend confirmation & research forecasts to review closed 1, 5 and 15 minute signals and current research predictions. The observer writes versioned forecast and score records to reports/monitor/forecasts after sufficient fresh training history. No remote model is needed.

## Scheduled monitoring on Windows

The current-user ApexTradeAI task starts the local Python watchdog with limited privileges. It checks each lock and heartbeat every 30 seconds. Check data/worker-health.json and both supervise journals. A stale but locked process is flagged for investigation. No forced termination. A clean manual stop, HALT or exhausted retry budget suppresses automatic restarts. After a clean supervised stop, explicitly rearm with `.venv\Scripts\python.exe -m apex.watchdog run` or replace run with observe. Review faults before an explicit manual restart. The local dashboard is launched separately.

Windows must be awake, on AC power and the user signed in. Task metadata is OS-managed. The source, environment and data stay on D:. To pause the watchdog, create data/PAUSE-SERVICE, then use stop and stop-observer to stop workers. To disable the trigger use `schtasks.exe /Change /TN ApexTradeAI /DISABLE`. To restore after moving to a fresh host, first verify no task with this name exists, then register from the same D: checkout with the following command.

```cmd
schtasks.exe /Create /TN ApexTradeAI /SC MINUTE /MO 2 /IT /RL LIMITED /TR "D:\ApexTradeAI\.venv\Scripts\pythonw.exe -I -B D:\ApexTradeAI\scripts\worker_service.py"
```
On Linux the same foreground watchdog can be launched from the project root via `.venv-linux/bin/python -B scripts/worker_service.py`. No Linux startup service is installed.

Expand Market acceleration & liquidity for the second, research-only view. An empty result is valid. A missing or stale observation never implies a tradable signal.

See [REQUIREMENTS_MATRIX.md](REQUIREMENTS_MATRIX.md) for scope, tests, remaining development and time-dependent evidence. Run the environment Python with scripts/check_matrix.py to verify the inventory.

For an optional one-minute research sample run `python -m apex.flow 1797560400000` from the configured environment. Supply a settled UTC minute in milliseconds already present in both local spot archives. Files in `data/aggregate-trades/` are rechecked on repeat calls. A missing or changed sealed file requires investigation.

Use `python -m apex.readiness` in the project environment to check the supervised installation. The uptime-only script checks a narrower condition. The combined check requires fresh worker receipts, actual snapshots and observer confirmation of the passing window. An error or an overlapping update may temporarily refuse readiness. Recheck on the next cycle. Training availability counts complete closed UTC partitions and permits recovered candles. It does not imply continuous observation or approval to trade.

The local dashboard displays market breadth, turnover of positive leaders and changes in volatility and correlation. Forecast competition tables populate after live models and complete outcomes exist. Live evidence remains stored under reports/operations and reports/monitor. `python -m apex.rehearse` is a separate L1 historical exercise.

Hourly public market context appears under Market acceleration & liquidity. Use `python -m apex.intelligence` for a cached inspection. Create `data/DISABLE-CONTEXT` to disable these additional automatic requests. Existing ledger, order policy and collector operate without them.

`python -m scripts.evidence` runs the tests with Python call tracing and compares observed module calls with the matrix. The platform-specific JSON stays in reports. The isolated script uses the CPython monitoring API without installing packages or changing global settings.

## Research results and offline scheduling

Open [the failure analysis](FAILURE_ANALYSIS.md) and [historical leaderboard](RESEARCH_LEADERBOARD.md), or expand Strategy leaderboard at http://127.0.0.1:8787 when the dashboard runs. The displayed order is within study, window and asset. The dashboard has no research-to-order switch.

Windows Task Scheduler runs ApexTradeAIResearch as the logged-on user every 15 minutes on this host, independently of Codex. Check with `schtasks.exe /Query /TN ApexTradeAIResearch /V /FO LIST`. Its command is `D:\ApexTradeAI\.venv\Scripts\pythonw.exe -I -B D:\ApexTradeAI\scripts\research_worker.py`. Use the project Python on Linux with `python -I -B scripts/research_worker.py` for one tick. No Linux service installed. One tick does at most one due computation. Use `python -m apex.readiness` for status. Running `python -m apex.research_queue` explicitly performs a manual tick. Use data/PAUSE-RESEARCH to prevent future launches of work. PAUSE-SERVICE and HALT also block new work. The task does not restart the live agents or override paper controls. Pausing leaves any in-flight bounded calculation to finish.

Keep reports/quant and the archived source receipts locally. Queue state records attempts before computation and recovers published results without repeating them. Two interrupted or failed attempts suspend that key for review. Investigate the error and preserve receipts before recovery. Never clear completed keys to regenerate favorable results. M2 will remain dormant until the first weekly sample matures on 2027-01-23 at 01:00 UTC.

S1 is complete. To recheck the paired statistics without fitting anything, load `apex.research_queue.load(folder(Storage()), "S1")["result"]` using the queue module's `folder` and `Storage`. Compare `apex.distributions.compare(result["series"])` with `result["comparisons"]`. Preserve the P1 and S1 receipts together.

Q2 uses archived books and minute bars for four UTC weeks beginning 2026-12-19. The first result becomes eligible on 2026-12-26 at 01:00 UTC and the last on 2027-01-16 at 01:00 UTC. Inspect coverage and missing counts in reports/quant/Q2-1.json through Q2-4.json after each scheduled tick. A null groups field means at least one asset fell short of 90% coverage.

The scheduled research launcher records entry, success or failure in data/research-health.json. Manual queue ticks leave this receipt alone. Run `python -m apex.readiness` to compare its age with actual ledger gaps and observer evidence. The watchdog records state changes and clock anomalies in data/incidents.sqlite. The research task also reconciles historical gaps into that database. The first three short gaps precede the monitored window. A clock regression suspends new launches until the saved time is reached again. Weekly results require a recent completed collector cutoff after maturity. Preserve the retry deadline in data/spot-retry-until across restarts.

Use `python -m scripts.evidence --compare` after both platform audits. It checks source fingerprints, matrix rows and linked module calls. The same source running under two interpreters cannot establish external replication.

See [the 40-section audit](SECTION_AUDIT.md) for implementation and evidence gaps. Preserve daily fit receipts alongside the corresponding model, review and state files. A completed asset fit is reused after an interrupted sibling fit. Two unsuccessful attempts on the same asset and day suspend that fit for review. An input or receipt conflict requires investigation. The scheduled research task logs changes in collector, observer and watchdog alerts without modifying their controls.

### Depth diagnostics

See [public depth sources and capture limits](DATA_SOURCES.md). The optional recorder stores a bounded research sample outside the ledger. Load it with apex.tape.load. For an isolated IOC replay supply apex.tape.execute with one asset's successive validated snapshots, a simulation Account, target, previous closed minute volume and UTC close. The first snapshot establishes the decision. The first snapshot at least 250 ms later determines the fill, subject to a second veto, a one-second deadline and a same-minute rule. Each fill consumes at most 1% per displayed level within 15 bp of the best quote. The remainder expires. Fees, additional slippage and doubled stress are explicit simulation assumptions. Midpoint, top-ten notional depth, pressure, microprice and depletion use only available book observations. No passive queue fill, measured exchange latency or claim of execution quality.

### Recurring weekly research

The existing Windows task keeps polling independently of a development session. W extends the calendar after the fixed cross-sectional studies. Each completed week has one new result with a unique source digest, a fixed hypothesis description and a repeat rationale under PROTOCOL.md. A failed publication can resume from its sealed evidence. If an indexed result disappears, restore the original receipt and investigate instead of retraining. The dashboard shows queued work and the latest W summaries separately from simulated trading performance. The calendar can continue on an awake, signed-in host with fresh collector evidence and available disk. The weekly procedure cannot authorize a paper strategy.

Backup expiry compares every older row in the known safety tables against the later verified copy when checksums differ. Unknown tables or amended rows prevent expiry. The monitor exposes configured resource limits, last feed observations, rate pauses, IOC status and realized and open marked P&L. The collector may be healthy between requests while a particular quote has already expired for execution. The separate 15-second quote veto remains unchanged.

### Independent CPU studies

[Opportunity and learning results](OPPORTUNITY_RESULTS.md) record two sealed studies. The normal scheduler needs neither lab. Only the Windows CPython 3.13 benchmark used `requirements-cpu-lab.txt` and the additive `requirements-rl-lab.txt`. Audit with `python -m scripts.audit --labs` and inspect changed artifacts before use. Keep wheels and isolated package targets in separate .cache/cpu-wheels, .cache/rl-wheels, .cache/cpu-lab and .cache/rl-lab directories under the project. Install reviewed files with pip's --no-index, --find-links, --no-deps, --no-compile, --require-hashes, --only-binary=:all: and --target. Never add them to global search paths or supervised workers. Scope PYTHONPATH to the benchmark process, use one BLAS/OpenMP thread, and set TEMP, TMP, TMPDIR, MPLCONFIGDIR, TORCH_HOME, TORCHINDUCTOR_CACHE_DIR and XDG_CACHE_HOME under the project .cache directory. Replay on this host with the ordinary environment and retained evidence. Never replace a missing receipt by training again.
