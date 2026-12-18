# Experiments

No investment hypothesis validated. Record attempted hypotheses including rejections, dataset fingerprints, training and evaluation intervals, trial budgets, corrected statistics and deployment decisions. See BENCHMARKS.md for engineering runs.

## Baseline v1, 2026-12-17

Dataset SHA-256 6b105e1253f9a5ab66f271c34ae68184edaf236be365bfcef751046451c954f7, exclusive development end 1797512880000 UTC ms. Two pairs × four deterministic benchmarks × two successive windows × two stress levels. Fixed rules with no fitting. Expanding prior intervals of 600 and 900 minutes followed by 21 bars for separation and warmup, then 279 evaluated minutes each. Each trial starts independently at 10,000 virtual USDT. One full minute between signal close and attempted execution. Assumed 10 bps fee per side, 4 bps full spread and 5 bps slippage per side, doubled under stress. Adverse open-price adjustment must fit inside bar extremes and pass a volume cap. No historical order book. Positions marked to final close without hypothetical exit fees. Report counts of 70 BTC and 64 ETH simulated fills across overlapping scenarios are engineering observations only. No return inference, selection or promotion. Reserve later data for independent evaluation.

## Baseline v2

Same fixed rules and development fingerprint. Added unannualized minute Sharpe and Sortino with zero reference return, count and P&L of fully closed round trips, win rate, profit factor, fill frequency and unscaled passive asset price change before costs. Undefined ratios remain null. This price comparison is not an executable trade. The split helper excludes training labels overlapping the boundary. No model fitted. Holm adjustment is unit-tested but unused because no family of valid p-values exists. No incremental strategy trials or promotion.

## Protocol A · frozen at 1560266

17,280 hourly rows across two assets, dataset aa3b7307b2dcb9bd6eff1075cced3bc0c3d087332343b1011bba84cd38768054. Report 9e2276fc2fc9bb59ba6596dd7de94f6eb336f34ea0e71ae488ea95cc27469428 covers 64 simulations. Final normal-cost net results in percent include a terminal cost reserve.

| Pair | Cash | Capped long | SMA | Momentum | Passive index |
|---|---:|---:|---:|---:|---:|
| BTC/USDT | 0 | -1.1396 | -1.5719 | -1.6902 | -22.16 |
| ETH/USDT | 0 | -1.5122 | -2.3961 | -2.0643 | -30.51 |

All six mean-return comparisons were nonpositive so the one-sided test conservatively returned 1 without drawing bootstrap paths. All Holm-adjusted values were 1. Reject activation. No retuning on these final 90 days. Do not compare exposures as equivalent. The uncapped passive price index is analytical only.

## Study B initial feature diagnosis

Dataset 141e065e7e4b281f98f62eb17132ed15d94242cc3f13282de6d58a7b70079b45. In first 180 days, 189 of 284 BTC alerts and 218 of 350 ETH alerts missed the 34 bps six-hour hurdle. False positives among all negatives 6.83% and 8.51%. Removing volume, direction or relative-strength gates increased those rates, sometimes reducing failure share among alerts. These overlapping training labels do not authorize any trade.

## B1 probability validation

| Asset and training days | Prevalence Brier | Logistic | Forest |
|---|---:|---:|---:|
| BTC 180 | .249614 | .249628 | .254247 |
| ETH 180 | .250211 | .258291 | .262201 |
| BTC 240 | .249936 | .249223 | .248526 |
| ETH 240 | .249845 | .253751 | .250352 |

Lower is better. Only one fold beats prevalence. No strategy authorization.

## B final, no qualifying model

Sealed report a0c64e7da15c5648c51a5c6be7f0d815b5154ddae0d5cd9049d72c27d712b8d9. Final net percent after costs, logistic, forest, equal blend and regime blend respectively. BTC −0.37472, −0.15253, −0.10386, −0.10386. ETH −0.08367, −0.03555, −0.19593, −0.19593. All eight comparisons failed. No shadow candidate. Last six hours lack complete outcomes, hence no new targets. These hypothetical results do not establish future performance.

## Discovery v1

Run discover for 12 combinations per pair over the first 180 development days of B. Trend, reversal or breakout with volume 0.8 or 1.2 times recent and optional peer-relative confirmation. Rank training net less drawdown over 120 days. Leave one day out, check 59 days plus stress, Holm across 24 tests. Three positive validation returns, none met all gates. Reused development data precludes independent validation. Do not rerun rejected ideas without new evidence. A finite grid avoids unbounded genetic or symbolic search and never loads generated code.

## Experimental control

episodes fits one-step Monte Carlo action values with bounded exploration on 120 B development days, with earlier cost and risk rules. After one gap day, 101 fixed 12-hour evaluation episodes per pair. Reward penalizes drawdown, turnover, exposure and unresolved exits. First tests found a wrong exposure key and actual data showed some exits could not fill. Fixed the key and report independent terminal marked returns with reserves and unresolved counts instead of compounding. Capped long had 3 unresolved BTC and 1 ETH exits. Learned policy stayed in cash. No improvement or authorization. No tuning on the final holdout. DQN and PPO would require a heavier sequential environment and additional evaluation. SAC does not match this binary action space.

relative fits log ETH on log BTC on 120 B development days only. Fixed residual scale, skip one day, every seven hours flag absolute standardized residual ≥2 and count contractions over six hours. 94 of 179 contracted. No stationarity or cointegration claim. Of 59 separate daily asset changes, BTC reached 3/5/10% on 5/4/0 days and ETH on 11/7/3 days. Nested counts are neither executable returns nor targets. The hypothetical three-leg test checks spread, latency skew, depth, fees and slippage on fixtures only. It cannot perform transactions.

## Study D • separate historical portfolio test

The first 270 days supplied estimation and 209 development episodes. The 90 held-out days used independent one-day, prefunded simulations. Values below are mean marked basis points per episode after simulated costs, including a reserve on unresolved positions. They cannot be compounded or treated as realized profits.

| Policy | Normal | Double cost | Adjusted p vs cash | Adjusted p vs equal |
|---|---:|---:|---:|---:|
| Equal | 1.918 | 0.877 | — | — |
| Inverse volatility | 1.952 | 0.919 | .310 | .819 |
| Minimum variance | 2.118 | 1.116 | .261 | .819 |
| Volatility target | .384 | .194 | .310 | 1 |

Each rule had 25 unresolved leg exits across both cost scenarios. None passed the corrected comparisons or exit criterion. This earlier window cannot establish forward effectiveness. Report digest `4c6722ae31e62a9a86664b380028b211fbb7c4ead2dc91d5088510c534ebaecb`.

## Tail diagnostics on B development data

First 260 days only. Input digest `889112cb5b0a1f3059f24b912dfa308f318f2d5966274bdd013d4dada7696cb1`. Of 136 daily observations, each market exceeded its unconditional 95% VaR twice. Mean forecast VaR and CVaR were 3.86% and 5.38% for BTC, 7.08% and 9.43% for ETH. Low-volatility BTC loss probability Brier was 0.306 versus 0.248 unconditional on 18 matching observations. Sparse states cannot justify selection. Only three distinct 30-day outcomes per asset support monthly checks. No claim of tail calibration, profitability or operational suitability.

## E1 development comparison · 2026-12-18

Reproduce with the project Python and `-m apex.lab`. Input 889112cb5b0a1f3059f24b912dfa308f318f2d5966274bdd013d4dada7696cb1. Report fe42e311015ec38ddf5155efc4682fdfc395fe7e1036faf9325665fb77a6bbff. Six asset windows, each 49 days. Arithmetic means of hypothetical marked returns after costs, in basis points. No compounding. Same-venue survivor and historical selection risks remain.

| Strategy | Mean | Double cost | Positive windows | Normal fills |
|---|---:|---:|---:|---:|
| Cash | 0 | 0 | 0 | 0 |
| Risk-capped hold | 138.34 | 131.02 | 5 | 52 |
| SMA | 39.23 | −12.41 | 2 | 739 |
| Momentum | 34.36 | −26.63 | 2 | 935 |
| Compact logistic | 6.43 | 4.32 | 3 | 40 |
| Full logistic | 12.09 | 5.97 | 3 | 56 |
| Extra trees | 0 | 0 | 0 | 0 |
| Equal blend | 5.81 | 3.36 | 2 | 38 |
| Relative dislocation | −54.32 | −91.30 | 0 | 714 |
| Compression breakout | −10.01 | −19.21 | 0 | 108 |
| Trend pullback | −37.15 | −66.28 | 0 | 436 |

All 42 Holm-adjusted p-values were 1. The hold control had open legs in all windows, with an exit reserve. Of 798 direction-specific residual extremes, 401 narrowed over the next six hours. The two regressions share assets and observations. Some folds stayed outside two training standard deviations almost continuously. This cautions against assuming stable spreads, cointegration or executable short legs. Only long spot dislocation was replayed. Convergence alone does not establish an edge.

The blend's fixed interval covered 91.28% with mean full width 5.114 percentage points. Volatility scaling covered 91.11% at width 5.502. Scaling widened all four models' mean intervals and improved coverage for compact logistic only. The six-feature model reduced average Brier deterioration from 0.00499 to 0.00151 versus prevalence. No model improved mean Brier. Six-hour labels overlap except in interval calibration and scoring.

| Prefunded blend | Mean bp | Stress bp | Mean simulated 30-day CVaR95 | Joint crash |
|---|---:|---:|---:|---:|
| Equal | 5.81 | 3.36 | 1.735% | −2.450% |
| Inverse volatility | 5.90 | 3.23 | 1.578% | −2.318% |
| Minimum variance | 6.08 | 2.99 | 1.395% | −2.156% |
| Target | 0.85 | 0.47 | 0.279% | −0.416% |

Each leg scales an isolated risk-checked replay without cross-funding. Portfolio tests have three distinct windows. Risk scenarios instead hold the specified weights at 4.9% total before target rescaling. Per rule and fold, 2,000 seeded 30-day paths resample synchronous daily asset moves from prior observations in seven-day blocks. The joint stress assumes BTC −40% and ETH −60%. No stop guarantee. These static shocks are separate from realized strategy behavior.

### Investigation of previous failures

All six final A benchmarks stayed negative even adding back the 528.94 aggregate USDT in reported fees across the six separate simulations. That arithmetic leaves slippage, spread, exit reserves and decisions unchanged. Five of eight B comparisons failed to improve Brier and all eight lost under stress. Of 24 earlier discovery trials only three were positive in validation, one was positive at double cost and none was significant. These results motivate testing lower turnover and stable residual regimes on future preregistered samples. No adjustment made to existing gates.

## Large-move diagnostic

Use `-m apex.moves` with local B development days 2–259. For each UTC day and each market, a new 10,000 USDT simulated account starts with a fixed entry target and requests liquidation for the last three hours. No future high determines an entry, exit or execution price. Each result below counts days reaching 3%, 5% or 10% respectively at normal costs.

| Asset | Intraday high vs open | Close vs open | Return on deployed funds for fully closed days | Marked account gain |
|---|---|---|---|---|
| BTC | 45 / 13 / 1 | 23 / 5 / 0 | 16 / 5 / 0 | 0 / 0 / 0 |
| ETH | 93 / 42 / 7 | 43 / 25 / 6 | 39 / 22 / 4 | 0 / 0 / 0 |

Normal costs left two BTC days and zero ETH days unresolved. Doubling costs changed fill feasibility and left 16 and three days unresolved. Across 258 episodes per market, simulated daily P&L from completed round trips averaged −0.981 USDT for BTC and −0.845 USDT for ETH. Mean marked account returns were −0.895 and −0.845 basis points. These historical counts establish no expected gain or profit target. All risk limits remain unchanged.

## Selection diagnostics

`-m apex.selection` reproduced all 24 previously recorded discovery validation paths over 1,416 hourly changes each. Return panel digest eecdff6ffa2a33ecc96456bdbdece42c5f113750d5ec4fbfa534a88c72468086. Following the [deflated Sharpe methodology](https://ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/), the highest hourly Sharpe of 0.02210 was below the 0.05718 multiple-selection reference, with a deflated score of 0.09355. The full cohort count, variation in observed ratios, skewness and Pearson kurtosis enter this calculation. Shared assets, correlated trials and serial dependence limit inference.

With [combinatorially symmetric partitions](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf), the first-half winner ranked at or below the other half's median in 33.57% of 70 partitions using eight contiguous blocks and 33.01% of 924 using twelve blocks. Tied winners share weight and tied scores receive midranks. Those fractions describe an existing cohort. They cannot demonstrate an investable edge, forecast future success or replace the mandatory chronological evaluation.

## F1 matched feature ablation

Run `-m apex.ablation` on the fixed development cache. Report digest 005cc23ad028cab1e8cc2711642764306ad608d6227505c23679bda29928ee3d. Training-only transforms and cluster centers, three clusters, normalized return CUSUM flags with half-unit drift and five-unit threshold. Clusters describe feature-space similarity and do not label known market states. The reference Brier was 0.255010 and ten-bin mean calibration error 0.057784. Positive gain indicates improvement.

| Added group | Mean Brier gain | Nonoverlap gain | Mean calibration error | Improved windows of six |
|---|---:|---:|---:|---:|
| MACD | −0.000108 | −0.000367 | 0.058163 | 3 |
| Bollinger | −0.001717 | −0.001531 | 0.067578 | 0 |
| ADX | −0.003611 | −0.002022 | 0.072180 | 1 |
| Combined technical | −0.005394 | −0.003831 | 0.080307 | 1 |
| Clusters and shift | −0.000561 | −0.000955 | 0.066849 | 3 |

Zero of 30 comparisons passed correction. The original inputs remain unchanged. These outcomes pertain to this feature design, time interval and classifier.

## G1 · delayed calibration

Across 1,170 non-overlapping six-hour labels within six development folds, rolling 90% intervals reduced mean width from 5.1593 to 4.7289 percentage points. Coverage fell from 91.28% to 90.43%. Downside misses changed from 46 to 45 and upside misses from 56 to 67. Mean interval score improved from 0.073706 to 0.072955, with gains on three folds. Two ETH windows covered only 88.2%. Direction Brier worsened from 0.256520 to 0.256922 with online adjustment. Best adjusted p about 0.06. No significant improvement in 12 comparisons and no model change. Synchronized asset outcomes can be dependent. No independence or future coverage guarantee. Run `python -m apex.calibration` after E1 to verify the archived evidence.

## H1 · public triangle quotes

Twelve three-symbol public book responses produced four sets. One exceeded the one-second request limit and stayed in the data as slow. Three sets yielded six directional observations. Same-receipt raw differences were all negative. The highest delayed raw difference was +2.26 bps, falling to −42.66 bps after assumed costs and −87.42 bps under double cost. All costed differences were negative. These are arithmetic screens, with no fill, profit or statistical evidence. A single response cannot establish simultaneous exchange timestamps. No tick rounding, order queue, partial fill, residual inventory or cross-venue transfer simulation. Check the fixed retained inputs with `python -m apex.triangle`.

## I1 · fixed CPU challengers

Run `python -m apex.competition` with local E1 evidence. Fold Brier means were 0.250022 training prevalence, 0.255010 logistic, 0.259930 histogram boosting, 0.251999 GRU and 0.254140 LSTM. Respective challenger mean simulated net returns were −5.99, −1.10 and −1.15 bp per 49-day asset window and −11.99, −4.82 and −3.92 bp under stress. Mean 90% interval coverage was 91.88%, 91.37% and 90.68%. Each had only one positive base window. None of 18 comparisons passed. These are development observations using overlapping labels and correlated markets. No model promotion.

R1 uses `python -m apex.replication` to accumulate P&L from carried quantity and incremental changes between marks. It independently reconstructs all E1 control signals, execution, costs and reserves while calling the same mandatory `authorize` veto. The two operating systems matched counts and terminal inventory flags in 48 of 48 cases. This cannot detect a shared policy or input error or substitute for an independent external evaluation.

J1 had 592 of 600 active aligned BTC bars and 596 ETH. 34 BTC and 37 ETH test events were observable with two extreme premiums each. Mean signed narrowing was 15.44 and 12.23 bp respectively, changing to 14.07 and −0.66 bp with a one-bar delay. None cleared the assumed 100 bp four-leg hurdle. Samples are tiny and log differences are descriptive. No cointegration claim, short trade, transfer or profit test.

K1 run with `python -m apex.evolution`. Six folds used 108 budget slots including 18 cached unchanged parents. The only positive training selection was ETH day 210 (relative strength above cutoff and volatility expansion crossing upward). Mean training label edge 5.37 bp after the nominal hurdle across 43 events. Its development replay lost 9.96 bp. Six nonoverlapping calibration entries fell below the ten needed for sizing. Across 147 separate day trials, adaptive funding remained zero and equal funding recorded 56 fills with negative mean net at both cost levels. No evidence of allocation outperformance. Positive funding was exercised separately on fixtures with the independent veto.

## L1 · drift and online evaluation

`python -m apex.rehearse` scored 690 six-hour predictions per asset with 14-day refits. BTC Brier was 0.274073 logistic, 0.251628 training prevalence, 0.254782 conditional. ETH values were 0.266993, 0.249436 and 0.250916. The conditional method shrinks the last 89 available same-regime outcomes toward training prevalence with weight 12 on the prior. Neither learner beat prevalence. Historical forecasts use the next hourly open at the boundary. Prospective forecasts start at the first full minute after issue, so scores are separate. No promotion.

500 seeded Gaussian trials compared 180 reference observations against 60 recent ones. No stationary volatility or correlation alerts. All strong injected shifts triggered (tripled volatility and sign reversal). The one-sided cumulative loss detector flagged 30/500 stationary paths and 500/500 paths with 15 injected high losses. Counts apply to the simulated endpoints only. Heavy tails, serial dependence, small groups and repeated checking limit interpretation.

The research catalog indexes discovery-v1, I1 and K1. A second import of the same evidence retained 132 entries without fitting models. These entries mix training screens and costed simulations. They are not 132 independent tests or a pooled significance calculation. Use the pre-registered correction within each family. Do not treat any of these trials as confirmatory.

M1, N1, O1, P1 and Q1 are recorded in [the diagnostic report](FAILURE_ANALYSIS.md). The [leaderboard](RESEARCH_LEADERBOARD.md) can be reproduced from the sealed receipts with apex.postmortem.markdown applied to apex.research_queue.leaderboard(Storage()). M2 is pending. No additional holdout access.

S1 paired losses and coverage are in [the diagnostic report](FAILURE_ANALYSIS.md). Protocol commit 3c61427 preceded execution. The result digest is `982b32ff69b22b29994ebbbd22fd9232c6e36bc91c1a0fc71613d1a320324cf5`. Both platforms verified the P1 parent digest and reproduced all six comparisons from retained rows. The catalog now includes 18 O1 and two S1 configurations for 152 total entries. No new approval. Q2-1 through Q2-4 are prospective descriptive studies with no scanner reads.

## T1, T2, T3 and U1

Registration b8c2c4a preceded measurements. [The analysis](FAILURE_ANALYSIS.md) reports loss attribution, all ablations and the breadth pilot. The spot archive for T3 covers 2023-05-26 through 2023-12-11 UTC, with the next day excluded. Its page digest is `eb7b41cbf1ebf81e2366bb581cab18cbeb51da10526a81640090d67471933468`. The pinned logistic implementation uses alpha 10, equivalent to the registered C of 0.1. No new dependencies.

| Study | Sealed result digest |
|---|---|
| T1 | `c13b737fd69accfd98dcec5989c33ac28ae58a38ee1b33f6922bd44d4c37bfae` |
| U1 | `7f69eaf2ab92cb1cd17bc81f93b4ff9012d092613aed03f083b782ac9a8998d3` |
| T2 | `445d830cf53c730710b304883b209049586b6f123f8aed307f7f9593e90ad72e` |
| T3 | `3ee7925638e382a6872d57b06927d20be033824812c4c7b72f3004bbbc81db71` |

The 272 catalog entries include 90 development and 30 disjoint historical replication trials. The T3 receipt contains the finalized family adjustment. Keep both historical windows closed for future selection. Recheck the retained forecasts and execution paths with `python -m apex.replication --challengers`. The reconstruction uses the same public archive, features, veto and author. It verifies arithmetic and alignment only.
