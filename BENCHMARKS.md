# Measurements

Windows, 2026-12-17. Default venv 150.8 MB and cache 37.0 MB reported by fastsh du after install. The 25-release wheel and advisory check, install, pip check and first server-time probe took 34.3 s combined. A separate CCXT process fetched time, one candle and one quote in 3.6 s including import. No trading results measured.

The initial two-pair snapshot (2,880 minute bars) took 10.43 s including process start. Two repeats at the same cutoff took 5.68 s together with zero new rows. Data directory measured 65.4 KB. Real foreground restart added four minutes per pair. Stop exited 0. Next sync inserted zero at the same cutoff. Offline data suite 14 tests in 0.636 s excluding imports.

Broad ticker scan and cached repeat completed together in 4.81 s including two imports. 3,776 records, 83 eligible and 20 watchlist rows at observation 1797527416726 ms UTC. Both results had identical observation time. 18 offline tests passed in 0.647 s. No predictive accuracy tested.

A warm-data sync in a new Python process took 2.77 s elapsed, 0.8125 s CPU inside main and 102.82 MiB peak working set via GetProcessMemoryInfo. No GPU job. Two replay commands took 1.95 s total including imports and cache hit. The same fingerprint was returned after a later sync. 27 offline tests in 0.677 s excluding imports. A synthetic 2,000-path, 30-day block bootstrap took 0.032 s. Times are observations on this host, not performance guarantees.

Backfill and native parity check plus cached replay took 10.94 s. Both pairs added 1,026 minutes each including catch-up. Ten of ten sampled buckets matched on 2026-12-16 at 00:00 UTC. Latest suite passed 31 tests in 0.970 s. The v2 reports retained identical fills and marked returns in all 32 cases. Data and reports measured 123.8 KB and 51 KB respectively.

Resume check passed 31 tests in 1.078 s, no interrupted writer and 282.24 GB available.

Study A acquisition plus full cached recheck 77.95 s, identical hashes, 495.7 KB. Initial study plus result verification 3.99 s. 35 tests in 1.128 s. 25 dependency checks and pip check passed.

40 tests in 1.209 s. Two live paper cycles completed in 11.15 s, repaired 170 minutes per asset, cash only, 10,000 virtual USDT. Second invocation identified duplicate. No active order route.

42 tests in 1.188 s. 8,532 classified observations and ablations in 2.0 s. Two archives 999.9 KB. Venv 379.1 MB and cache 94.2 MB after ML wheels.

45 tests passed in 1.48 s. Four CPU folds took 6.805 s, 6.0 CPU seconds, peak working set 201.4 MiB.

48 tests passed in 1.452 s. Study B ran in 13.155 s with 12.36 CPU s and 204.04 MiB peak. Seal check returned identical metadata in 2.49 s.

50 tests in 1.445 s. Two imports plus tests in 5.73 s. Four stable rejections and one cash champion.

52 tests in 1.442 s. Rehearsal and tests took 8.32 s. Cached rerun 0.97 s. Seed 42 stationary fixture yielded zero alarms over 905 overlapping windows. Artificial sustained shift detected after 8 hourly errors.

54 tests in 1.54 s. Suite and discovery 8.4 s. 24 candidates, three positive validation results, zero after screening.

55 tests passed in 1.428 s. Suite and intervals 7.74 s. Overall coverage 92.77% BTC, 87.66% ETH over 235 nonoverlapping outcomes each.

57 tests in 1.455 s. Live context plus suite 10 s. Two valid books and seven recent events. No errors.

59 tests in 1.487 s. Default council reports disabled. Tests used provider fixtures, no AI spend.

61 tests in 1.479 s. Tests plus 202 evaluation episodes and control arms took 5.48 s.

66 tests in 1.947 s. Forced child exit 77 with uncommitted transaction recovered original state. Tests plus live paper catch-up 8.60 s. Both pairs added 18 bars. Cash unchanged.

67 tests in 2.516 s. Local HTTP integration rejected bad host and missing token. Edge rendered 1400px and 520px captures. Start returned HTTP 200 with fresh prices and both minute regimes. Stop accepted.

68 offline tests passed in 2.591 s. Suite plus 720 simulated hours completed in 13.87 s. All 30 duplicates rejected. No changes to the live ledger from rehearsal.

Windows CPython 3.13 passed 69 tests in 2.847 s and WSL Ubuntu CPython 3.14 in 11.642 s excluding imports. Both environments passed the 32-release integrity review. Windows .venv 379.1 MB, .venv-linux 382.4 MB, .cache 210.4 MB. For a synthetic 60-day, 86,400-row partition scan, python -m scripts.benchmark_sync measured five-repeat median 310.1 ms before and 12.2 ms after in-process checksums. First passes took 309 and 358 ms respectively. Data in this benchmark compresses unusually well. A full hash still costs file I/O. Optimize only for repeat sync. The active process needs a restart to load changed code.

73 tests passed in 2.870 s on Windows and 12.220 s on Ubuntu WSL. Relative analysis 1.16 s. Latest retained screen initially included 88 eligible assets.

74 tests in 2.814 s Windows and 13.160 s WSL. First 12/12 heartbeat checks matched unique committed paper records on both systems.

78 tests took 2.588 s on Windows and 16.534 s on Ubuntu WSL. Two online snapshot calls returned identical checksums, 66 ledger rows, 63 health minutes and five models, 114,688 bytes across three SQLite files.
Phase 17 check at registration had 64 matching successful minutes without gaps. No prospective comparisons made.

82 tests in 3.139 s. Forward before start returned pending and zero finished windows. Live reconciliation now 66/66.

84 tests in 3.157 s on Windows and 16.400 s via WSL. Observer standalone audit including startup took 1.15 s. First monitored review found no errors.
Confirmed D ends exactly at B start with no temporal overlap. No D observations accessed before registration.

Study D collected 17,280 hourly records in 16.03 s. Development and final evaluation took 3.312 s wall, 2.75 s CPU, 110.62 MiB peak working set on Windows. Windows 87 tests in 2.608 s, Ubuntu WSL 87 in 16.992 s. Independent report checker counted A 6, B 8 and D 4.

91 tests in 3.955 s on Windows and 44.912 s on Ubuntu WSL while running concurrently. Read-only paper audit median 2.283 ms for 78 existing records across 21 Windows runs. An initial test failed because the verifier conflated a rejected proposal with a fill. Corrected and retested.

Windows passed 94 tests in 3.282 s and Ubuntu WSL in 18.183 s. Dashboard snapshot median 92.82 ms over 21 Windows reads, 9,974 bytes at the time. Headless Edge rendered the four rejected candidates, regime scores and independent backup status.

tail-risk took 2.500 s wall, 1.922 s CPU and 103.43 MiB peak working set on Windows. 98 tests passed in 3.362 s on Windows and 17.525 s on Ubuntu WSL.

Windows 100 tests in 3.592 s, Ubuntu WSL in 18.217 s. First context partition 2,037 bytes. First archive 132.34 ms, median repeat check 118.94 ms over ten repeats. Both book summaries present at completion, unavailable one millisecond earlier.

Windows 103 tests passed in 2.926 s and Ubuntu WSL in 18.206 s. A deterministic simulation of 1,440 wakeups with 650 ms lateness left 16 uncovered minutes under the previous relative cadence and zero with the UTC schedule. Real wall-clock verification remains pending.

Windows 107 tests in 3.256 s, Ubuntu WSL in 19.314 s. Median 41.27 ms over 11 projection calls on local BTC and ETH partitions. First rising fixture was too smooth and triggered the uncertainty veto. Added explicit coverage for this case and confirmed a higher-variation trend.

Windows 114 tests in 4.297 s and Ubuntu WSL in 20.050 s. Median supervisor disk and paper preflight 104.20 ms over eleven Windows checks with concurrent test workloads. The production paper restart had 91 healthy of 93 elapsed minutes and retained the previous cutoff.

117 tests passed in 4.755 s on Windows and 20.659 s on Ubuntu WSL. JSON inference averaged 21.4 microseconds over 1,000 calls on an existing B development sample, excluding model training, feature construction and storage. Reconstructed estimates matched the pinned estimators to ten decimal places in a deterministic fixture. Edge rendered trend votes and the empty forecast state.

122 tests passed on Windows in 5.093 s and Ubuntu WSL in 21.486 s. The first recovery restored 182 candles per pair. Windows task handoff at 02:29 UTC produced two independent supervisor PIDs. The prior active sessions had exited with status zero.

Protocol E Windows first pass 7.118 s wall, 6.469 s CPU and 198.99 MiB peak working set. One shared feature matrix per asset. Cached replay including imports, page validation and fingerprint checks took 3.288 s. 127 tests passed in 5.804 s on Windows and 22.650 s in Ubuntu WSL. Fixed a deprecated logistic parameter and inconsistent digest ordering for numeric JSON keys during recovery. Original report remained intact.

130 tests passed in 5.758 s on Windows and 22.376 s in WSL. In-memory scanner comparison medians over 21 runs on synthetic 100, 500 and 1,000 asset snapshots were 1.01, 5.29 and 10.61 ms. Excludes I/O and forecasting. One live sample had 50 common eligible names. The new analysis makes no additional network calls.

133 tests passed in 5.980 s on Windows and 22.251 s in WSL. For the same 194-row paper history, median of eleven subsequent snapshot calls fell from 86.69 ms to 7.44 ms. Initial calls took 102 and 133 ms respectively. OS file cache, concurrent workloads and history length affect these numbers. Display cache lifetime is 30 s. Admission and HALT remain uncached.

135 tests passed on Windows in 5.742 s and WSL in 24.121 s. Audit checked all 40 sections, all 13 AODE clauses and 100 inventory files. The first run identified a dashboard path error, corrected before acceptance. Rechecked 32 PyPI releases and pip dependency consistency on both operating systems.

138 tests passed in 5.589 s on Windows and 23.959 s in WSL. Selection diagnostics ran in 2.078 s on Windows including startup, reconstruction, verification and 994 symmetric comparisons.

Three indicator tests in 0.002 s. Streaming 6,240 BTC hours to 6,192 aligned outputs took 36.85 ms median over eleven runs. No future rows are used in prior outputs.

F completed in 5.602 s including imports. Aligned baseline Brier differences between F and E were zero in every fold. 144 tests passed in 5.955 s on Windows and 24.228 s on Ubuntu WSL.

Spot flow sample at 2026-12-18 02:20 UTC. BTC 3,256 and ETH 1,381 aggregate records matched all OHLCV fields. DuckDB wrote 32,986 bytes of Zstd Parquet total. Cold CLI 5.068 s, cached 1.026 s with identical receipt and digest for each pair. One sample only. 147 tests passed on Windows in 6.223 s and WSL in 24.648 s. 211 cash cycles reconciled.

Readiness CLI 0.886 s with 215 reconciled cash cycles. 210 distinct successes in 393 elapsed minutes with 182 missing and no halt. No full fresh UTC day yet. Windows 150 tests in 5.917 s and WSL 150 in 26.184 s. Matrix inventory covers 110 code, config and test files.

G1 Windows focused tests plus cold study 7.250 s, saved fold recheck 3.145 s. 153 tests passed on Windows in 5.769 s and WSL in 26.206 s. The independent checker reconciled 219 cash cycles.

H1 Windows pilot 17.439 seconds for 12 reads. Saved evidence SHA recheck 1.139 s including output filter. Windows 157 tests in 6.005 s, WSL 157 in 26.651 s. Verified 227 cash cycles. Matrix accounts for 114 project source, test and configuration files.

I1 cold CLI 8.326 s wall, 7.594 s CPU. Initial peak memory probe failed. Cached verification 2.455 s wall, 193.63 MiB peak working set after fixing the process handle. Six fit and inference times totaled 0.367 s histogram boosting, 1.579 s GRU, 1.564 s LSTM. Windows and WSL 161 tests in 6.185 and 26.764 s. 672 ledger cycles verified.

R1 Windows 2.273 s wall, 2.047 s CPU and 102.82 MiB peak. WSL CLI including startup 8.493 s. Both platforms matched all 48 controls with maximum absolute differences 6.34e-15 net or smaller, 2.28e-13 fees, 1.96e-14 turnover and 3.04e-15 drawdown. Two focused tests passed plus the 120-file matrix check.

J1 first pass Windows 2.757 s wall, 0.797 s CPU, 113.68 MiB peak. Cached verification with output selection 1.083 s. Windows and WSL each passed two new tests. Matrix checked 122 files.

K1 Windows CLI 4.155 s wall, 3.781 s CPU, 198.81 MiB peak. Both platforms passed 168 tests, Windows 5.987 s and WSL 29.627 s. Rechecked 679 cash cycles.

L1 Windows rehearsal 11.553 s wall, 10.891 s CPU, 192.83 MiB peak. 173 tests passed on Windows in 6.779 s and WSL in 27.290 s. Dashboard script parsed in Node. First fresh sample covered 57 common markets of 77 eligible. Corrected local test command import and HTML nonce selector during checks. The collector continued and 684 ledger cycles reconciled.

Windows first implementation undercounted collector.log by 35 bytes due to cached enumeration metadata. Changed Windows to explicit file stats. All 18 paired totals then matched, median 85.469 ms before and 39.891 ms after, a 2.14× speedup on this tree. Run `python -m scripts.benchmark_disk`. Windows and WSL passed 175 tests in 6.223 and 22.937 s, with 685 ledger cycles verified.

Initial three public reads 2.466 s wall and 82.43 MiB peak. Additional capitalization verification 1.263 s including interpreter startup. The initial dominance label implied percent but the feed returned a fraction. Verified the scale with Bitcoin and total market caps. A repeated command read retained values. 180 tests passed on Windows in 6.534 s and WSL in 22.982 s. Node parsed the dashboard JS and its API returned all three groups.

Windows evidence suite 12.567 s including interpreter startup and instrumentation, WSL 49.003 s. Each passed 188 tests with no skips. All 118 groups citing test modules and Python code exercised their linked Python modules. Six groups cite non-Python sources with tests, 21 are manual. No statement or branch coverage inferred. Both dependency graphs passed pip check. 32 pinned release metadata and hash checks passed. 694 reconciled ledger cycles.

Repeated local indexing took 3.132 s including three archive checks, with 132 rows preserved. Evidence suites passed 191 tests per platform with no skips (Windows 10.875 s and WSL 50.346 s wall time). Confirmed 139 inventoried files across 145 matrix groups. The 118 test groups referencing Python modules exercised all their cited modules.

Windows single-thread worker cold wall seconds / peak process MiB M1 1.65 / 104.7, N1 8.30 / 204.2, O1 5.08 / 204.6, P1 1.17 / 118.4, Q1 1.06 / 100.7. Combined initial JSON including state 212,073 bytes. Managed storage snapshot 226,814,774 bytes and 281,375,956,992 bytes free. Evidence audit 202 tests, zero skips each on Windows and WSL, 118 fully exercised module groups, 6 non-Python and 21 manual. Ledger verified through cycle 726. Dashboard API returned 170 entries, five completed jobs, active writer and current observer. Scheduled no-op returned 0.

Dec 18 resume at 16:27 UTC measured 794 verified distinct minutes of 1,200, 405 missing observations and no halted minutes. Independent accounting check subsequently reached 800 cycles. The catalog verified 150 entries before S1.

S1 took 1.530 s wall and 1.000 s CPU inside the Windows queue. The receipt was 439,995 bytes with 319 validation starts and 711 training samples per pair. One attempt, no queue errors. A second tick waited. Windows and WSL reproduced all six comparisons from the sealed rows. The evidence suites took 14.675 s and 57.882 s respectively including startup, with 207 tests and no skips each. The audit covered 151 files and 145 groups. All 118 groups with Python sources and linked tests exercised their cited modules. Six have only non-Python sources with tests and 21 remain manual.

The 214-test evidence runs took 20.650 s Windows and 75.699 s WSL including startup. Both mapped 118 Python groups, six non-Python and 21 manual across 153 files. The scheduled no-op finished within two seconds of recorded entry. The ledger check reached 821 cycles with 816 healthy minutes of 1,222.

T3 import took 9.293 s for 20 pages and 9,600 hours. Scheduled T1, U1, T2 and T3 wall / CPU seconds were 0.123 / 0.109, 0.626 / 0.594, 27.839 / 22.547 and 9.660 / 9.359 respectively. The queue held 4,938,202 JSON bytes including 120 resumable trial files. Managed space used 232,209,768 bytes. A separate calculation of all 240 paths took 5.597 s Windows and 15.006 s WSL. Largest absolute net reproduction error was 2.89e-15 or less. The evidence suites took 13.038 s and 57.181 s respectively with 222 tests, no skips and identical row classifications. 157 source, test and configuration files audited.

The final 229-test instrumented runs took 12.516 s on Windows and 58.969 s on WSL including startup. Both had zero skips. A synthetic scheduler test initially moved wall time without advancing the monotonic clock, causing a third incident as designed. The recovery fixture now advances both clocks. A separate test retains the large clock-step case. The 17:04 UTC scheduled worker ran in about one second with no worker alerts.

T audit reconciled 120 decisions without refitting. Maximum base closed trades 16, best raw worst-case p .07946. V collection used 36 existing public spot requests for historical pages plus time checks, 17,280 asset hours in 27.2 s. Page digest 35966824c8c4863e5d5b182b1df7fb82394ffb92885c2efe3795eb54b8da4674.

V1-1 took 4.469 s wall and 4.234 s CPU, V1-2 2.992 s wall and 2.906 s CPU. Eight trials, 2,520 forecast values including contemporaneous variants. Reconstructed all 48 paths on Windows and WSL, maximum absolute net difference 6.36e-15 or less. Digests af57971c197846a09224cd40327ae0e26297e0c09c4329dc2b605dd06fd36a27 and b3154805072be5183120c3a3bc4bf6b8df4768c2fd0c43a7b49b79f5d923d10a. First fixture run caught a non-native boolean in scalar verification and an invalid mock. Both corrected before collection of trial results.

Optional public partial depth sample on 2026-12-18. One connection, 15 s, 151 BTC and 149 ETH snapshots. Maximum consecutive receipt gaps 139 and 199 ms. One BTC depth drop over 50%. No duplicates. Gzip 19,824 bytes. Both environments read 300 valid books with digest 38551819ef3c16101f9d150aa02a1078356d65cf9159d1aa79c524fab5d8f6e5. These are receipt gaps, not measured exchange latency. Initial full tests flagged the two missing matrix references before the inventory update.

W synthetic throughput check, Windows single-threaded. Generated 552 snapshots of 100 symbols, hashed the dataset and processed 138 decision hours plus both scorecards in 0.225 s, excluding process startup and archive I/O. Group summaries occupied 36,570 uncompressed JSON bytes. This test measures computation only.

Constrained allocation diagnostic throughput on synthetic estimates. Three batches of 200 full searches on Windows took 0.1153, 0.1149 and 0.1162 seconds excluding startup. Median 0.58 ms per solve. Utility matched independent exhaustive enumeration for a fixture with correlation .8. No trading performance estimated.

Windows prospective indexing baseline. Ten repeated scans of 90 empty forecast slots took 0.308, 0.306 and 0.329 seconds in three batches after initialization. Median 30.8 ms per scan. This excludes model fitting and populated-history decoding. The regression fixture used three nonoverlapping labels per pair. No live performance conclusion.

2026-12-19 local. Windows and WSL each passed 263 tests with zero skips. Evidence snapshot 3592ade0d04abdab6533d7874dca9849c8d99bb775de8cef71f9b1cdae8bffe8 matched. Fresh local dashboard snapshot 206 ms including storage measurement, two available feeds and no rate pause. Verified 32 project releases and both dependency graphs.

## X and Y · 2026-12-19

[Detailed results](OPPORTUNITY_RESULTS.md) include all 88 forecast paths by method, horizon, period and pair, the 20 agent/control comparisons and the portfolio diagnostics. Single-thread Windows CPU. X took 104.94 s, Ubuntu forecast replay 20.39 s. Y took 50.53 s and Windows action replay 17.45 s. The 18 CPU and 12 RL wheels occupy approximately 337 MB downloaded and 1.14 GB unpacked in local caches. No runtime dependency changes or activation. The Y collector stopped on a truncated hourly close before training, quarantined the timestamp and suppressed dependent episodes.
