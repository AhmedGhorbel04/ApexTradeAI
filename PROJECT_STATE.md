# ApexTrade AI · 2026-12-18

Phase 17 live observation is open. The first record was at 20:28 UTC. Only the cash policy is approved. No credentialed interface, leverage, real orders or noncash approval. Phases 7 and 14 did not pass their performance gates. Later work remains isolated research and operational monitoring. Phase 18 has engineering checks only.

## Latest verification

At 5c0ea4b the 65 partial and six failed groups were reviewed in GAP_AUDIT.md. T2/T3 had inadequate Monte Carlo resolution and separate participation and performance failures. V1's eight trials all abstained. Both systems reproduced the selected V features, forecasts and 48 cost paths. The independent Windows task continues in offline mode with fresh-data gates for Q2, M2, U2, V2 and recurring W. Public depth capture is optional and separate. See REQUIREMENTS_MATRIX.md and TASKS.md. Recheck timestamps on resume. Do not restart healthy workers to pick up changes.

## Resume safely

1. Read AGENTS.md, this file, TASKS.md and ROADMAP.md. Inspect Git status, recent log, private visibility of AhmedGhorbel04/ApexTradeAI and origin/main before changes. Preserve uncommitted work.
2. Check `scripts/apex.cmd status`, `data/observer.json`, and `reports/operations/latest.json`. Confirm process liveness and fresh timestamps. Never start a second writer or observer. Keep HALT until deliberate review. The active host is Windows. Never run concurrent Windows and WSL writers.
3. Run `python -m apex.readiness` from the project environment and compare with reports/operations/first-window.json if present. Preserve all outages. See the incident below. Check the observer, backup and ledger even when scripts/check_uptime.py passes.
4. The Windows ApexTradeAI user task supervises both workers. Confirm the machine is awake, signed in and on AC, check data/worker-health.json and verify actual progress before any intervention. Stop flags persist. See README.md for deliberate shutdown and recovery. The dashboard is launched separately.
5. Run the suites before extending the code. CPython 3.13 Windows in .venv and CPython 3.14 Ubuntu WSL in .venv-linux. Dependencies, hardware limits and storage locations are in HARDWARE.md, README.md and the lock files. Preserve D: caches and ignored local evidence. No GPU requirement.

## Checkpoint history

The newest entries are at the end. Follow the open list in TASKS.md in preference to historical next steps.

- Public two-asset spot monitoring, causal daily partitions, scanner snapshots, book metrics and sanitized event metadata. Two distinct context snapshots verified. No reconstructed historic depth or news.
- Sealed studies A, B and D each used 17,280 hourly records. All 14 final noncash tests in A/B failed. No allocation in D passed. Never reuse these final windows for selection. Protocol C has fixed prospective dates. See PROTOCOL.md and EXPERIMENTS.md.
- Independent paper veto, simulated accounting, emergency stop, recovery, risk latches, transaction fingerprints, daily local SQLite backups, monitoring and dashboard. 720-hour accelerated cash rehearsal only. The BTC and ETH model competition, drift and learning exercises are research. Shadow transitions and rollback use fixtures, no real qualification.
- Development diagnostics include 24 discovery trials, uncertainty undercoverage, three distinct monthly asset risk outcomes per pair, allocation controls, a costed discrepancy screen and an experimental bandit. No demonstrated profitability. No paid or hosted AI.
- Audit scripts check sealed reports and reconcile the full cash ledger. They are a second implementation by the same developer. Independent replication and the long-run operational gate remain open. Check KNOWN_ISSUES.md, BENCHMARKS.md and CHANGELOG.md for limitations and measurements.

Windows and Ubuntu WSL passed 103 tests. Writer restarted with UTC scheduling. At 86 elapsed minutes the verifier counted 84 distinct healthy observations and no halt. Next check actual timestamps and continue causal market research while the 24-hour gate runs.

107 tests passed on Windows and Ubuntu WSL. First trend snapshot stored at 1797544613741 ms UTC with two abstentions. Observer reconciled 92 paper cycles. Next inspect settled scores after at least one full hour, coverage and data gaps. Keep real-time acceptance separate.

114 tests passed on both platforms. Switched to watch-run and watch-observe, with dashboard separate. The paper writer detected a repeat cutoff and recorded no duplicate. Observer reconciled 96 unique rows. Use supervised commands instead of standalone run and observe for automatic restart after an unexpected worker exit. Next check data/supervise-run.json and data/supervise-observe.json alongside the heartbeat and receipt.

117 tests passed on both platforms. Supervised writer and observer reloaded. Confirmed the forecast status is collecting and no live forecast exists. Confirmed 99 reconciled ledger records and 94 healthy of 96 elapsed minutes, one missing and one incomplete. Next verify non-overlapping trend labels, the 24-hour reliability window, protocol C and first live model after the fresh-data requirement. See TASKS.md.

## 2026-12-18 · worker recovery

The old hosted sessions disappeared after the last successful cycle at 23:16 UTC on Dec 17. Cause unknown. The restarted writer at 02:18 UTC backfilled 182 candles per market. Preserve the 181-minute gap in live observations and never synthesize missing quotes or scanner records. The midnight C pilot boundary was missed. Both original Codex worker sessions exited cleanly during handoff. Windows Task Scheduler launched both replacements. Check data/worker-health.json, data/observer.json, actual cutoff progress and scripts/check_uptime.py before launching anything. The dashboard remains separate. Next run the fixed development comparison in PROTOCOL.md and complete the requirements audit.

Protocol E completed on B development pages only. No promotion and no changes to sealed periods. 127 tests passed on Windows and WSL. Both platforms loaded the checked report. Next benchmark separate descriptive scanner diagnostics and audit requirements against source and tests.

130 tests passed on Windows and WSL. Scheduled observer relaunched cleanly while writer remained active. Dashboard API showed 50 comparable markets from 76 eligible, with 29 liquidity exclusions and no alerts in the measured sample. Independent research only. Next audit Sections 1–40 and check worker health.

133 tests passed on both systems. The dashboard display caches only disk figures for up to 30 seconds. The separate storage admission check always rescans. Large-move diagnostic completed on development data. Next reconcile the full requirement matrix.

The requirements audit mapped 145 grouped requirements and 100 source, configuration, script and test files. 135 tests passed on both platforms. The audit distinguishes an elapsed-data wait from a missing component or a failed experiment. Next quantify selection bias on the original development trial family and update the matrix. Cash only.

138 tests passed on Windows and Ubuntu WSL. The original discovery cohort reproduced 1,416 validation hours per trial. All existing decisions stand. Next evaluate technical feature additions with matched chronological controls. No use of final samples.

Three technical indicator tests passed with prefix, gap, flat and monotone controls. Next run exploratory F as registered before opening its forecast comparisons.

Protocol F completed. All five additions worsened mean Brier. All six controls exactly matched protocol E. No deployment. 144 tests passed on both platforms. Next review supervisor evidence and reconcile task priorities against the matrix.

Public aggregate trade sample verified for both assets at 2026-12-18 02:20 UTC. The later receipt time prevents backdating. Keep flow out of decisions. Next verify recovery notes and observation gates.

At 03:00 UTC the separate audit, backup, watchdog, observer and collector checks passed. The rolling window and complete training days did not. Recheck with the project Python and -m apex.readiness. Use the 145-row matrix and TASKS.md to distinguish pending engineering from prospective measurements. Never change deployment on a time check.

G1 reproduced the E1 baseline and rejected adaptation. Only three of six interval scores improved and none passed Holm. Keep the current forecaster unchanged. Review risk and data readiness independently.

H1 finished. No quote path remained positive after cost assumptions. No change to the two paper symbols. Next check -m apex.readiness, inspect prospective trend coverage without looking at C comparisons, then follow TASKS.md. Live monitoring runs outside Codex. See REQUIREMENTS_MATRIX.md for limitations. All 157 tests passed on both platforms.

I1 completed from cc22100. No improvement over prevalence. Next independently reconstruct the four historical controls and run research-only cross-venue diagnostics. Preserve all final partitions.

R1 matched all 48 fixed controls including double costs on both platforms. Same veto and dataset. External performance audit remains open. Next collect bounded J1 public OHLC observations.

J1 is sealed locally. Four price anomalies failed the assumed cost hurdle. No new streaming dependency. Next investigate drift and portfolio constraints on archived folds.

K1 tested 90 distinct combinations and retained 18 parents without redundant work. None qualified. No actual deployment or model approval. Next implement scheduled drift and prospective model competition.

L1 live code installed. Watchdog relaunched the observer cleanly after a controlled upgrade. Collector PID stayed unchanged and dashboard reloaded. First shift report measured reduced ETH volatility without trading or retraining. Prospective scores wait for fresh data. Next improve resource usage and repeat the repository-wide audit.

Storage scans optimized and checked on both operating systems. Keep both long-lived workers active. The optimization loads on the next normal process start. Next add bounded public context and repeat the audit.

New hourly enrichment activated on the Windows observer and verified in the dashboard API. No retained data can be backdated. Next audit every matrix group, runtime placeholders and evidence before further experiments.

Section audit passed on Windows and WSL with 188 tests and 137 inventoried files. No skipped cases. Focused checks included the task launcher and isolated stop flags without interrupting the live worker. 32 pinned releases passed the current local advisory and wheel audit. Next implement a persistent deduplication check for overlapping research hypotheses.

Shared catalog reconciled 132 trials, including 24 original rules, 18 I1 model trials and 90 K1 hypotheses. First collector rearm attempt occurred before clean process exit and was refused. After a recorded clean exit, normal rearm succeeded and the watchdog launched the updated collector. Check consecutive live cutoff times and observer health. Next pursue disjoint verification data and independent replication. No current candidate qualifies for paper deployment.

M1–Q1 completed on 2026-12-18. See FAILURE_ANALYSIS.md and RESEARCH_LEADERBOARD.md. O1 has 18 rejected trials and zero promotions. Tests passed 202/202 per platform. The independent interactive ApexTradeAIResearch task checks every 15 minutes. Five results persisted and a scheduled no-repeat run exited zero. Next quantify uncertainty in paired variance loss and distribution predictions. Do not open C or repeat final A/B/D. Keep the original reliability and 30-day gates.

At 16:25 UTC on Dec 18 both supervisors launched workers following a second interruption. Paper cutoffs jumped from 12:41 to 16:25 UTC, missing 223 minutes. Cause unverified. Preserve the original 181-minute outage as well. The 16:24 UTC research task returned -2147020576. Verify the next scheduled run before relying on it. S1 and Q2 designs frozen before execution.

The 16:29 UTC scheduled research tick returned zero and preserved prior attempts. The observer subsequently verified 801 ledger cycles. At 16:34 UTC the independent check counted 806 paper cycles and 801 healthy distinct minutes of 1,207. Collector, watchdog, observer, audit and backup checks passed. Uptime and the observer window remained open.

S1 sealed on the development prefix. See FAILURE_ANALYSIS.md for the BTC CRPS finding, opposite ETH result and interval undercoverage. Both systems verified the retained paired statistics and passed 207 tests. Q2 is scheduled with the first weekly result due no earlier than 2026-12-26 01:00 UTC. Next check actual uptime and subsequent observer receipts. Require a disjoint pre-registered sample for any confirmatory work. Keep C sealed and cash as the only approved policy.

Dec 18 host evidence confirms an unexpected shutdown followed by a large clock correction. See KNOWN_ISSUES.md. The 16:49 UTC Task Scheduler invocation published its own receipt and preserved all prior results. Both platform audits passed 214 tests. Watchdog and collector changes load on the next natural launch. Healthy workers were left running. T1–T3 and U1–U2 registered before evaluation.

Windows Task Scheduler completed T1, U1, T2 and T3 once each. Its regular 16:59 UTC tick returned zero, recorded waiting and repeated no trials. Separate accounting matched 240 paths on both platforms. Neither trading gate changed. The 222-test audits matched across 157 files and 145 groups. Use FAILURE_ANALYSIS.md and REQUIREMENTS_MATRIX.md. Check the actual ledger and scheduled task receipts on resume and preserve both outages. No scanner comparison from the C period was read.

Final recovery check on Dec 18 at 17:05 UTC found 831 verified minutes of 1,237 and 836 ledger rows. Neither interruption expired from the rolling window. The 17:04 scheduled task check found no worker alerts. Both environments passed 229 tests and matched the evidence snapshot. See SECTION_AUDIT.md for dispositions. New per-asset training checkpoints and paper receipts apply when the collector next starts normally. Do not restart healthy workers for this change. Keep cash and the elapsed-time gates.

See GAP_AUDIT.md for all 71 outstanding Partial and Failed groups at 5c0ea4b. T2/T3 reconciliation found a bootstrap design defect and separate economic rejection. No amended decisions. V registered before new data collection.

V1 added eight rejected trials to the leaderboard (298 rows) and catalog (280 entries). At 19:29 UTC Task Scheduler completed V1-1 computation during a source change and encountered ImportError in registration. Its next invocation reconciled the sealed result, ran V1-2, cleared the error and retained one attempt per block. Both completed. Review now imports before fitting. No change to paper eligibility. The queue records its next deadline and reserves four prospective disjoint V2 blocks.

The optional depth recorder passed local validation on 300 public snapshots and has exited. It is separate from the long-lived collector. At 21:41 UTC the rolling 1,440-minute window contained 1,034 verified minutes with both long interruptions still in scope. The watchdog, collector, observer, scheduled research, backup and ledger checks were healthy at the check. No passing first-window receipt yet.

W now calculates future weekly deadlines in the existing offline worker. It starts after the eight M2 blocks, with the first receipt due 2027-03-20 01:00 UTC. Only fresh disjoint blocks qualify. No historical backtest, automatic model approval or changed paper settings. Use the dashboard for pending deadlines, coverage and descriptive Brier results.

The scheduled research task now checks registry freshness on exchange-confirmed minutes. It can retire a stale research model and restore cash. No active noncash strategy or new policy permissions. The constrained allocation solver is offline only and has no qualified input. Keep Phase 7, 14 and 17 gates closed pending independent evidence.

Added a rolling index for published forecast and settlement evidence, a checksum for the daily loss history and a regression comparison on the second and subsequent fits. The classifier, cadence and paper guard are unchanged. These long-lived worker code changes take effect on normal restart. The current machine has no trained monitor yet. The first full training window is still conditional on all 30 days of complete data.

2026-12-19 local. From 76cd963, 14 engineering groups met their stated scope after testing. 62 Done, 51 Partial, six Failed, 22 Research, two Waiting and two Deferred. Historical performance outcomes and manual statuses unchanged. Worker code updates apply on normal restart. No forced restart.

## 2026-12-19 · X and Y sealed

271 instrumented tests on Windows and Ubuntu WSL, no failures or skips. 40 sections, 145 groups, 167 files. Done 64, partial 49, failed 6, research 22, waiting 2, deferred 2. Snapshot `468458b72e8802001fe32e5fd74a92dbf50da0ab511661b232e9f845d7d154f0`. Both A/B/D and ledger checks passed at 1,262 cycles. [Results](OPPORTUNITY_RESULTS.md) close 12-01 and 16-03 at evaluation scope. No deployable model. Review the catalog before further research. Preserve X/Y receipts, other sealed evaluations and C blindness. Keep scheduled observation independent of the lab environment.
