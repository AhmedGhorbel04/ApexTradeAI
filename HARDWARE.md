# Hardware and resource limits

Inspected before installation on 2026-12-17 UTC. Windows 11 x64 build 26300, Intel Core i5-10300H @ 2.50 GHz, eight logical CPUs. GlobalMemoryStatusEx reported 15.82 GiB usable and 4.19 GiB available. NVIDIA GTX 1650 Ti Max-Q, 4096 MiB VRAM, 3303 MiB free, driver 617.42. nvidia-smi sees the GPU. No CUDA workload verified. D: is an ADATA SU680 with no seek penalty, 476.83 GiB capacity, 263.05 GiB free at inspection.

64-bit CPython 3.13.5, Git 2.49.0.windows.1, gh 2.108.0, Codex CLI 0.178.0, Docker CLI 29.8.1, Node 22.16.0 and RTK on PATH. No uv, gcc, pip-audit or gitleaks on PATH. Avoid the separate 32-bit Python 3.10. Require prebuilt wheels for native modules. System Python and developer tools already on C: stay there.

Start with one collector, DuckDB with two threads and a 256 MiB buffer limit, one CPU research job at a time, no local LLM or GPU training. Measure resident memory separately from database limits. Reserve 20 GiB free and cap managed data at 10 GiB initially. Recheck headroom at runtime.

Ubuntu WSL x86-64 provides Python 3.14.4 without system pip or ensurepip. Local .venv-linux on D: uses a verified pip wheel and CPython 3.14 wheel hashes. No Linux OS packages or C: applications installed. Existing WSL system remains in its original location.
