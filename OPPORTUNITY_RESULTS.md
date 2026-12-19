# Cost, opportunity and learning audit · 2026-12-19

Decision remains cash. These are bounded offline spot diagnostics. The [protocol](PROTOCOL.md) keeps C blind and reserves no execution rights. Local sealed reports and public input pages stay on D. Review the [earlier failures](FAILURE_ANALYSIS.md) alongside these results.

## Separating sparse opportunities from failed forecasts

T2/T3 had 120 of 120 below 20 completed trades, even before the other gates. A second problem in that experiment was p-value resolution. With 2,000 draws and 120 comparisons, even the smallest possible first Holm value is 120/2,001. The best observed raw result was about .07946. No retrospective correction changes the verdict. X used a separate registered family, 24,999 draws and the unchanged 5% limit.

X1 and X2 start on 2021-10-01 and 2023-01-01 UTC. All 64 pages supplied 480 contiguous valid hourly candles each, totaling 30,720 observations. Each period reserves 40 days for training, one for embargo and 39 for evaluation. In each 39-day slice, 311 disjoint three-hour targets and 77 twelve-hour targets fit per asset after delay. The table pools the two periods. Each cell counts positive / above 34 bp / above 68 bp moves from delayed open to open. These coarse hurdles omit quantity, market impact and re-entry effects. They are retrospective capacity counts only.

| USDT spot | 1h / 1866 | 3h / 622 | 6h / 310 | 12h / 154 | 24h / 76 |
|---|---|---|---|---|---|
| BTC | 924/397/186 | 301/191/124 | 155/104/76 | 76/60/45 | 37/33/30 |
| ETH | 924/455/231 | 315/208/140 | 151/122/87 | 75/62/56 | 36/36/33 |
| ADA | 879/536/286 | 290/216/160 | 140/114/81 | 69/60/51 | 31/27/25 |
| BNB | 913/493/232 | 321/217/145 | 162/124/88 | 78/65/58 | 38/37/31 |
| DOGE | 881/495/268 | 298/209/139 | 145/110/83 | 66/57/51 | 33/31/27 |
| LINK | 896/590/365 | 299/236/170 | 154/120/100 | 72/66/57 | 37/35/35 |
| SOL | 902/615/409 | 290/240/201 | 154/130/110 | 75/69/65 | 36/34/33 |
| XRP | 919/514/240 | 304/219/149 | 147/111/92 | 71/61/49 | 34/31/28 |

Only BTC and ETH enter the simulator. Six U1 names have later selection and survivorship bias. More moves above a hurdle cannot establish tradability, point-in-time eligibility or skill. At 24 hours only 38 starts per asset and period are available. Increasing the horizon reduces available decisions even where the fraction above costs rises.

## X · 88 held-out comparisons

Each learner row covers eight paths. Other rows regroup the same observations. The reference is training prevalence. Lower Brier and ten-bin absolute calibration error (ECE) are better. Counts sum across paths and overlap in market time. The trade column counts completed base round trips. The minimum column counts trials clearing 20 completed trades at both costs. Fees are mean base quote units on 10,000 starting capital. Returns are mean net basis points per 39-day test. Seconds sum feature selection, fit and forecast time, excluding execution tests. Blends reuse predictions.

| Group | Brier | Ref | ECE | Signals | Trades | Minimum | Fees | Base bp | Double bp | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| logistic | 0.24216 | 0.22978 | 0.12202 | 183 | 121 | 2 | 14.762 | -11.129 | -24.622 | 0.0562 |
| histogram | 0.23896 | 0.22978 | 0.09558 | 139 | 92 | 2 | 11.228 | -9.598 | -14.388 | 0.2605 |
| without_relative | 0.24011 | 0.22978 | 0.08791 | 176 | 112 | 2 | 13.672 | -2.531 | -18.639 | 0.0439 |
| xgboost | 0.24044 | 0.22978 | 0.11158 | 148 | 92 | 2 | 11.24 | -0.598 | -8.293 | 0.3694 |
| lightgbm | 0.23959 | 0.22978 | 0.0988 | 134 | 93 | 2 | 11.351 | -3.667 | -10.675 | 1.3345 |
| catboost | 0.23353 | 0.22978 | 0.08297 | 96 | 74 | 2 | 9.002 | -16.251 | -15.818 | 0.6963 |
| river | 0.25179 | 0.22978 | 0.1364 | 277 | 149 | 3 | 18.197 | -8.971 | -23.1 | 0.1588 |
| gru | 0.23486 | 0.22978 | 0.10523 | 144 | 72 | 1 | 8.843 | 12.317 | 2.872 | 0.6927 |
| lstm | 0.23552 | 0.22978 | 0.10251 | 27 | 28 | 0 | 3.413 | -4.78 | -1.955 | 0.6669 |
| equal | 0.23683 | 0.22978 | 0.0906 | 157 | 94 | 2 | 11.474 | 0.441 | -5.062 | 0.0048 |
| adaptive | 0.23705 | 0.22978 | 0.08792 | 157 | 94 | 2 | 11.477 | -0.812 | -6.707 | 0.2418 |
| 3 | 0.22355 | 0.21673 | 0.06993 | 910 | 409 | 9 | 9.101 | 5.492 | -1.584 | 3.127 |
| 12 | 0.25479 | 0.24283 | 0.13398 | 728 | 612 | 11 | 13.564 | -13.779 | -21.395 | 1.3988 |
| X1 | 0.25033 | 0.23953 | 0.10595 | 1148 | 728 | 20 | 16.118 | -24.753 | -32.697 | 3.092 |
| X2 | 0.228 | 0.22004 | 0.09797 | 490 | 293 | 0 | 6.548 | 16.466 | 9.717 | 1.4337 |
| BTC/USDT | 0.23015 | 0.22648 | 0.07985 | 318 | 215 | 1 | 4.795 | 7.441 | 2.659 | 3.1067 |
| ETH/USDT | 0.24818 | 0.23309 | 0.12406 | 1320 | 806 | 19 | 17.87 | -15.728 | -25.639 | 1.4191 |
| all | 0.23917 | 0.22978 | 0.10196 | 1638 | 1021 | 20 | 11.333 | -4.143 | -11.49 | 4.5258 |

* Of 17,072 scored predictions, 1,638 reached .55. All survived the regime exclusion. Fifteen trials never filled. A signal is a target interval, so consecutive signals can share inventory and risk exits can lead to another entry. No unresolved forecast inventory remained. X1 supplied all 20 trials with sufficient trades. X2 had at most 17 per trial. Sparse actionable signals persist even where price moves exist.
* Base net was positive in 44 trials. Only 40 were positive at both costs, 15 exceeded controls at both and 17 beat training prevalence on Brier. No trial combined sufficient trades, closed inventory, positive net above all controls at both costs and improved Brier. The smallest worst-cost raw p was .07728. All Holm values were 1. No threshold changed.
* Mean probability exceeded realized frequency by 3.20 percentage points on BTC and 8.52 on ETH. ETH generated 19 of the 20 high-count trials yet suffered heavier fees and worse calibration. BTC also missed prevalence on average. These separate periods support investigating overprediction and turnover. They cannot attribute the earlier BTC/ETH change to a single cause.
* Removing the relative group improved logistic mean calibration and reduced losses, but still missed prevalence. Three-hour forecasts calibrated better than twelve-hour forecasts. Their positive average net disappeared under stress. The regime-weighted blend reduced ECE slightly versus equal weights while worsening Brier and both cost outcomes. Positive GRU means lack adequate participation and corrected evidence.
* Existing episodic Monte Carlo abstained on both pairs in both periods. Daily equal / parity / minimum variance / target base bp were −4.149 / −4.234 / −4.644 / −0.646 in X1 and 1.283 / 1.332 / 1.568 / 0.194 in X2. Double-cost means were −5.803 / −5.931 / −6.589 / −0.894 and 0.261 / 0.304 / 0.508 / 0.010. X2 had five unresolved legs per method at base and eleven under stress. Isolated days cannot establish continuous equity performance.

X collected in 38.83 s and ran in 104.94 s wall time including controls, checks and persistence. Independent ledger arithmetic matched all 176 forecast paths within 4.37e-15 net. Ubuntu rechecked labels, decisions and reconstructed paths from sealed forecasts without optional trainers using `apex.opportunity_study.verify(Storage())`. This shares original inputs and signals. It does not independently reproduce model training. Result SHA-256 `4801570d07a3fd7223e3fa4eee1685f07a1c194b6dcee16cfd4c0c4fd8cfd5e8`.

### River fixture

No steady-stream ADWIN alarms. The level shift triggered both input and frozen-error alarms after 32 samples. Concept inversion triggered only error after 32 samples. Frozen / updating second-half Brier was .03185 / .00278 steady, .45596 / .19500 on shifted levels and .67493 / .24807 on inversion. Each 2,048-step stream took 11.5–11.8 ms. These planted changes test mechanics. X found no market Brier win for the River classifier.

## Y · CPU feasibility and reward

Y1 and Y2 start on 2020-09-01 and 2021-03-01 UTC. Y1 supplied 1,920 hours per asset. Y2 retained 1,913 per asset after six missing hours and one invalid close per asset. Seven missing hours include the malformed candle which closed only 58.146 seconds after open on BTC. The collector stopped on detection. Timestamp quarantine before any fit excluded every affected joint episode. No interpolation or substitute period. Train/test counts per pair were 65/66 and 61/57. Observations include only 49 closed bars. Each episode starts flat. These are single-step decisions with a simulated 12-hour outcome.

Each group shows long requests, completed base trades, unresolved counts, fit/prediction seconds including the first cold import, then mean net, mean reward, worst drawdown and mean turnover in basis points for base and double costs. Repeated veto-controlled entries can exceed request counts. Unresolved legs remain failures.

| Block | Pair | Method | Requests | Trades | Open | Open 2× | s | Net | Reward | DD | Turn | Net 2× | Reward 2× | DD 2× | Turn 2× |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Y1 | BTC/USDT | cash | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Y1 | BTC/USDT | dqn | 16 | 17 | 0 | 0 | 0.088 | 0.566 | -2.262 | 16.249 | 252.497 | 0.234 | -2.821 | 18.716 | 252.591 |
| Y1 | BTC/USDT | long | 66 | 68 | 1 | 7 | 0 | 1.704 | -10.055 | 21.396 | 1018.564 | 0.647 | -20.98 | 22.228 | 974.217 |
| Y1 | BTC/USDT | ppo | 48 | 50 | 1 | 6 | 14.551 | 1.447 | -7.508 | 16.249 | 751.415 | 0.744 | -16.236 | 18.716 | 699.668 |
| Y1 | BTC/USDT | sac | 42 | 43 | 1 | 7 | 0.25 | 1.064 | -7.015 | 21.396 | 646.584 | 0.412 | -17.228 | 22.228 | 616.779 |
| Y1 | ETH/USDT | cash | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Y1 | ETH/USDT | dqn | 9 | 9 | 0 | 0 | 0.084 | 1.276 | 0.092 | 7.994 | 134.526 | 1.052 | -0.229 | 8.855 | 134.576 |
| Y1 | ETH/USDT | long | 66 | 74 | 1 | 3 | 0 | 0.104 | -14.262 | 26.62 | 1106.314 | -1.281 | -19.592 | 29.104 | 1091.722 |
| Y1 | ETH/USDT | ppo | 32 | 35 | 1 | 3 | 0.053 | -0.377 | -8.579 | 26.62 | 526.697 | -0.959 | -12.555 | 29.104 | 511.924 |
| Y1 | ETH/USDT | sac | 44 | 49 | 1 | 3 | 0.253 | -0.693 | -10.978 | 24.623 | 734.161 | -1.614 | -15.497 | 25.442 | 719.267 |
| Y2 | BTC/USDT | cash | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Y2 | BTC/USDT | dqn | 12 | 15 | 0 | 1 | 0.11 | 0.049 | -4.137 | 27.479 | 259.472 | -0.293 | -6.378 | 28.307 | 250.581 |
| Y2 | BTC/USDT | long | 57 | 70 | 0 | 2 | 0 | -3.754 | -25.122 | 65.798 | 1201.334 | -5.778 | -31.871 | 69.021 | 1200.343 |
| Y2 | BTC/USDT | ppo | 21 | 26 | 0 | 1 | 0.064 | -1.167 | -9.362 | 59.476 | 447.111 | -2.04 | -12.49 | 62.721 | 437.92 |
| Y2 | BTC/USDT | sac | 32 | 37 | 0 | 1 | 0.274 | -2.494 | -13.829 | 65.798 | 633.516 | -3.651 | -17.42 | 69.021 | 641.432 |
| Y2 | ETH/USDT | cash | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Y2 | ETH/USDT | dqn | 15 | 21 | 0 | 0 | 0.105 | 1.078 | -7.167 | 45.127 | 362.57 | 0.488 | -8.059 | 48.401 | 362.577 |
| Y2 | ETH/USDT | long | 57 | 78 | 1 | 2 | 0 | -1.247 | -30.992 | 68.495 | 1349.688 | -3.042 | -35.915 | 74.144 | 1341.188 |
| Y2 | ETH/USDT | ppo | 31 | 42 | 1 | 2 | 0.061 | -1.294 | -18.525 | 68.495 | 731.204 | -2.505 | -22.325 | 74.144 | 722.3 |
| Y2 | ETH/USDT | sac | 29 | 38 | 1 | 2 | 0.333 | -3.111 | -19.927 | 68.495 | 659.104 | -3.703 | -23.048 | 74.144 | 650.765 |

All learned policies had negative stressed mean reward on every asset and interval. DQN made few requests, including only nine on Y1 ETH. It left an open position on stressed Y2 BTC. No reliable superiority to cash. These short CPU runs establish feasibility only. No pretrained weights or deployed policies. Y took 50.53 s including checkpointing and replay. Standard Windows verification without trainers took 17.45 s. Retained action replay digest `1e50cb9db726a7ccb2527e25836838850b10f9b023952239ebaf9149e7a06bc2` via `apex.reinforcement.study(Storage())` with default verification only.
