# Measurements

Windows, 2026-12-17. Default venv 150.8 MB and cache 37.0 MB reported by fastsh du after install. The 25-release wheel and advisory check, install, pip check and first server-time probe took 34.3 s combined. A separate CCXT process fetched time, one candle and one quote in 3.6 s including import. No trading results measured.

The initial two-pair snapshot (2,880 minute bars) took 10.43 s including process start. Two repeats at the same cutoff took 5.68 s together with zero new rows. Data directory measured 65.4 KB. Real foreground restart added four minutes per pair. Stop exited 0. Next sync inserted zero at the same cutoff. Offline data suite 14 tests in 0.636 s excluding imports.

Broad ticker scan and cached repeat completed together in 4.81 s including two imports. 3,776 records, 83 eligible and 20 watchlist rows at observation 1797527416726 ms UTC. Both results had identical observation time. 18 offline tests passed in 0.647 s. No predictive accuracy tested.
