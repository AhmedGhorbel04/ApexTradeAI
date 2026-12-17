# Project state

Phase 0 and initial dependency selection verified 2026-12-17 on Windows. Private origin AhmedGhorbel04/ApexTradeAI, first checkpoint 53cac6e. See HARDWARE.md and BENCHMARKS.md for limits. Python 3.13.5 in .venv, DuckDB 2.0.1 and CCXT 4.5.98. Advisory and wheel digest checks, pip check, imports, public time, kline and quote probes passed. Reviewed skill blobs match upstream. Linux untested. Next build incremental collection and test gap repair, storage limits and restart.

Phase 2 initial Windows data gate passed. The next task is to implement costed baseline replay. First verify the research-only scanner against broad public snapshots without expanding the two-pair execution universe. Windows setup, test (14 passed), live backfill, idempotence, run, stop, restart and status verified. No running collector left. See KNOWN_ISSUES.md. Training and simulated execution have not started.

Research scanner checkpoint. Live bulk and cached scan passed and all 18 tests passed. Run includes research scanning after complete sync. No return prediction or authorization from ranks. Next test delayed execution, vetoes and chronological baseline replay.
