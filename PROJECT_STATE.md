# Project state · 2026-12-17

Phase 3 development replay, Windows. Phases 0–1 and the initial two-pair data gate are verified on this host. Private origin AhmedGhorbel04/ApexTradeAI. See git log for checkpoints. CPython 3.13.5 in .venv, CCXT 4.5.98 and DuckDB 2.0.1. No GPU training. At inventory 4.19 GiB RAM available. See HARDWARE.md for constraints and BENCHMARKS.md for measurements. New sync process peaked at 102.82 MiB.

Windows setup, 25 release checks, pip check, skill hashes, 27 offline tests, live sync, duplicate reruns, foreground stop and restart, broad scan and cached repeat passed. First two-pair development replay produced 32 scenarios with stable dataset identity after sync. No reliable inference from one day. No approved model, ongoing training, paper portfolio, live order path, dashboard, external AI or background collector. Linux and sustained operation unverified. See KNOWN_ISSUES.md.

Resume with git status, log, private remote verification, scripts/apex.cmd test and status. Next follow TASKS.md. Preserve data/development.json and avoid using later observations for tuning. Current reports, data and caches stay local on D:.
