# ApexTrade AI · 2026-12-17

Phase 17 live reliability observation began at 20:28 UTC. Initial paper decisions stayed in cash. An accelerated rehearsal covered 720 isolated historical hours with synthetic books. Live acceptance needs 1,440 observed minutes with 95% distinct successes and no halt. This has not yet been established. Phase 18 prechecks are read-only while monitoring. Nothing has qualified for noncash deployment.

## Recovery

Read AGENTS.md and TASKS.md, inspect local status, recent commits, origin visibility and remote main. Use scripts/apex.cmd status and inspect the actual heartbeat before starting processes. If already running, leave the writer alone. If inactive, use dashboard or run. Never remove HALT automatically. A stale writer marker is cleared by successful locked recovery. Never run Windows and Linux writers together. Test with scripts/apex.cmd test. Check reports with .venv/Scripts/python.exe scripts/verify_results.py. No system service or automatic Windows login task installed.

## Verified work

- Private origin AhmedGhorbel04/ApexTradeAI. Project-local ML4T guidance recognized. Dependency audits cover 32 releases. Local managed caches, environment, data and logs on D:. See HARDWARE.md and BENCHMARKS.md.
- Windows CPython 3.13.5 and Ubuntu WSL CPython 3.14.4 passed 69 tests. The Linux environment is .venv-linux. Windows paper loop and dashboard verified locally. No exchange credentials.
- Studies A and B each used 17,280 sealed hourly records. Both final windows consumed. All 14 final noncash tests failed. No retuning against either period. Data hashes, decisions and limitations in EXPERIMENTS.md. Never infer profitability from these results.
- SQLite paper ledger, independent veto, recovery tests, descriptive scanner, market context, model diagnostics, bounded research, drift rehearsal, fallback to cash and a loopback dashboard implemented. Deployment and research are separate. Research replay is single-asset. No actual live model shadow qualification or long-duration reliability signoff.
- Preliminary cross-check verifies seals, rejection rationale and cash reconciliation. This is a second implementation by the same developer, not an outside audit. Review TASKS.md before extending functionality.

Both platforms passed 73 tests. AODE research includes a scoring function and costed triangular discrepancy screen. Neither has any approved live inputs. Seeded the screened archive from the last observed snapshot.

Windows and Ubuntu WSL both passed 74 tests. Background dashboard and paper loop restarted on the updated collector. First twelve recorded minutes matched ledger entries. Next verify scripts/check_uptime.py at the end of the observation period.

78 tests passed on Windows and Ubuntu WSL. First online snapshot at checkpoints/safety/utc-20804 independently reconciled. Existing writer left running, new daily backup hook loads at next restart.
Study C registered for 2026-12-18 through 2027-01-15 UTC. Next implement the evaluation against point-in-time data with censoring, embargoed output and a fixed hypothesis family.

82 Windows tests. Study C forward reports pending. No comparisons before 2027-01-15 UTC. Next automate read-only reliability evidence and C scheduling.

84 automated tests passed on Windows and Ubuntu WSL. The observer is a separate process. It verified 68 distinct live minutes with 71 total paper ledger entries including pre-test records. Next check reports/operations/latest.json and first-window.json if present. Only run observe if data/observer.json is stale and no observer is active.
Study D registered. Next collect its disjoint older pages without disturbing live data and implement bounded allocation controls.

Study D finished. 87 tests passed on Windows and Ubuntu WSL. No allocation qualified. Do not reuse A, B or D holdouts. Next monitor the verified window and prospective C. Cash remains the sole approved policy.

Windows and Ubuntu WSL passed 91 tests. New paper rows use atomic SHA-256 receipts with a separate latest marker. Historical rows retain their original format. Next reload the observer and writer, then verify the migration without resetting the reliability window.

The paper loop and observer were restarted on 3fa8e50, preserving the original ledger. One restart minute was incomplete. The first verification after restart counted 80 ledger rows, 76 healthy minutes out of 77, no missing minutes and no halt. 94 tests passed on Windows and Ubuntu WSL. The dashboard now checks observer freshness before displaying verified uptime. Continue monitoring and assess regime-conditioned tail risk on development data.

98 tests passed on Windows and Ubuntu WSL. The tail-risk command measured 136 one-day forecasts and three distinct 30-day outcomes per asset. Monthly calibration remains inconclusive. Next preserve successive book and event observations with explicit as-of availability, without changing the prospective scanner.

100 tests passed on Windows and Ubuntu WSL. The first collector context summary was archived. The observer samples completed snapshots without additional requests. Next verify more than one capture and benchmark short-horizon research using only information already available at each prediction timestamp.
