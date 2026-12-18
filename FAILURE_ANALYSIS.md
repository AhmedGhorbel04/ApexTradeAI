# What failed in the historical research

2026-12-18 UTC · Spot simulations only · [170 strategy and control rows](RESEARCH_LEADERBOARD.md) · [Folds and budgets](PROTOCOL.md) · [Earlier detailed results](EXPERIMENTS.md)

**Keep cash.** No tested candidate has established a statistically reliable, executable net edge under the existing gates. Rejection covers four distinct outcomes here. Some rules lose after costs, some fail to generalize, some almost never fire, and others have too little independent evidence. Failure to show an edge does not establish its absence.

## Data, labels and validation

M1 reads published A, B, D results, verifies their report digests and reproduces all 24 Grid validation returns, drawdowns and fill counts under both cost settings. No new A, B or D final evaluations. N1 reproduces all 42 historical development Brier scores to tolerance before diagnosing the forecasts. O1 deliberately reuses development windows, so surviving these tests could only justify another independent study. C remains sealed.

N1 checked 6,240 consecutive hourly bars per asset in the verified B development prefix. No zero-volume hours, zero flat BTC closes and two unchanged ETH closes. Good coverage cannot rule out venue or survivor bias, bid/ask bounce or unavailable executable quotes. All windows share a single venue and two large assets. Direction labels overlap by five hours. Expanding fits of 1,866, 3,066 and 4,266 rows have only 311, 511 and 711 nonoverlapping six-hour starts. Each 49-day scoring fold has 1,170 labels but only 195 disjoint starts. Shared markets and longer dependence reduce information further.

| Asset and boundary day | Up % | Above 34 bp % | Mean six-hour bp | SD bp |
|---|---:|---:|---:|---:|
| BTC 110 |52.31|35.56|9.4|113.6|
| BTC 160 |51.97|31.03|3.2|89.2|
| BTC 210 |53.25|29.57|4.3|85.3|
| ETH 110 |51.62|40.68|15.6|216.3|
| ETH 160 |50.77|40.86|2.3|174.3|
| ETH 210 |58.72|48.21|34.7|183.6|

Rates use all labels. Moments use disjoint starts. Even the strongest mean was only about 0.19 standard deviations. A correctly predicted small rise often misses the cost hurdle. A label above that hurdle is still a close-to-close hypothetical move. Signals face a full bar of delay and can be vetoed, unfilled or closed before six hours.

## Predictive failures

Brier loss measures mean squared error of the up probability. Lower is better. Training prevalence scored 0.249872 in training and 0.250022 outside training on average. ECE uses ten fixed bins. Bias is predicted minus empirical frequency. Alert counts below refer to overlapping labels where p ≥ 0.65 and expected change > 34 bp outside restricted states. They are neither independent trials nor realized trades.

| E1 or I1 fit | Train | OOS | Disjoint OOS | ECE | Bias | SD of p | Alerts | Correct up | Above cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Compact logistic |.245024|.251533|.251583|.0516|−.0429|.0608|80|54|49|
| Full logistic |.242074|.255010|.256520|.0578|−.0467|.0824|143|85|76|
| Extra trees |.242943|.250560|.250366|.0435|−.0375|.0290|0|0|0|
| Equal blend |.242266|.251259|.251732|.0481|−.0424|.0533|52|36|34|
| Histogram boosting |.218606|.259930|.259323|.0725|−.0464|.0862|79|42|35|
| GRU |.241640|.251999|.250603|.0563|−.0400|.0692|49|20|16|
| LSTM |.239579|.254140|.253405|.0628|−.0458|.0570|26|10|8|

- Boosting has the largest train-to-test deterioration, 0.041324. The full logistic model improves on compact in training and loses to it out of time. Both patterns are consistent with overfitting or distribution shift. No model improves the mean all-label prevalence score.
- Extra trees gives the narrowest predictions, consistent with heavy shrinkage or underfitting. Zero orders cannot establish execution quality. The blend moderates probability error but stays worse than prevalence. GRU and LSTM miss direction on most alerts and each has one positive window of six. More model capacity lacks support.
- All seven underestimate up frequency by 3.75–4.67 percentage points on average. In 693 bullish observations the Brier deterioration versus prevalence ranges from about .0077 to .0413. All seven also deteriorate on 355 breakouts. Six improve in 371 bearish observations, where a spot long cannot monetize a correctly predicted drop except by avoiding exposure. Sideways accounts for 4,342 of 7,020 labels. Seven abnormal labels are inadequate for inference. These are post-hoc strata.
- Mean disjoint Spearman association with future returns for 24-hour momentum decays from −.113 in training to −.062 out of time. Volume ratio changes from −.045 to +.053, matching training sign in only one of six windows. Correlation drops from +.099 to +.055. No feature reaches .07 absolute mean test association. Individual signs are exploratory given dependent folds and feature multiplicity.
- F1 adding MACD, Bollinger, ADX, combined indicators or cluster/shift features worsened mean probability error by .000108, .001717, .003611, .005394 and .000561. Zero of 30 corrected passes. G1 rolling intervals reduced mean width but increased upside misses from 56 to 67, with only 88.2% coverage on two ETH windows. Online direction calibration worsened disjoint Brier to .256922. L1 refitted logistic and conditional prevalence both lagged ordinary prevalence on both assets. Recency alone did not solve drift.

## Trading and execution failures

Net and stressed means below are **basis points of simulated account return per asset window** unless labeled daily. Each starts independently. A 10 bp fee, 2 bp half spread and 5 bp adverse slippage per side imply a nominal 34 bp round trip on deployed capital. Bar extremes, volume participation and risk checks constrain fills. Doubling assumptions changes eligible fills. Adding back fees holds the observed path fixed and still includes other frictions. Neither exercise identifies a causal frictionless return.

- A final passive prices moved −22.16% BTC and −30.51% ETH. Capped hold averaged −132.59 bp despite low turnover. SMA and momentum averaged −198.40 and −187.73 with 434 and 614 total fills. Each individual loss survives adding back fees. Directional exposure and churn both matter. Earlier minute-scale baseline smoke runs had only 279 evaluation bars per split and no independent inference.
- B final logistic, forest, equal and adaptive blends averaged −22.92, −9.40, −14.99 and −14.99 bp. All eight results were negative. Even the small ETH probability gains of forest, equal and adaptive (.000566, .000514, .000542) did not translate to positive net. BTC error worsened across all four. Equal and adaptive gave identical final net by asset. B doubles the forecast hurdle during stress, confounding selection and costs.
- Grid breakout and reversion lost across all eight variants each. Only three ETH trend variants were positive. All 24 training nets were nonpositive. Volume thresholds and relative confirmation changed outcomes without stabilizing them across assets. One validation result remained positive at double cost. Deflated score .09355 and split-ranking instability around 33% reinforce the selection risk. All Grid adjusted p values were 1.
- E1 control hold gained 138.34 bp on average in a different period, with open exits. SMA and momentum flipped from +39.23 and +34.36 to −12.41 and −26.63 under stress. Compression, dislocation and pullback had zero positive windows and averaged −10.01, −54.32 and −37.15 bp. Dislocation produced 714 fills and its residual often stayed extreme. Only 401 of 798 extremes narrowed. The two regressions share assets.
- E1 compact, full and blend averaged +6.43, +12.09 and +5.81 bp with only 3, 3 and 2 positive windows. Delaying full logistic by one extra hour cut its mean to +4.89 bp and reversed ETH day 160. All 42 corrected comparisons failed. I1 histogram, GRU and LSTM averaged −5.99, −1.10 and −1.15 bp. None improved under stress.
- K1 screened 90 unique training rules. Five asset windows abstained. The chosen ETH day 210 crossing had 43 qualifying training events yet lost 9.96 bp in validation. Six calibration entries missed the required ten. Adaptive funding correctly stayed zero. The episodic RL agent found negative estimated action values in all 17 observed states per asset with at most 18 BTC or 22 ETH examples per state. Both 101-episode tests tied cash. No evidence for relaxing the reward or entry gate.
- D minimum variance, parity, target and equal returned +2.118, +1.952, +.384 and +1.918 bp per isolated day. The strongest corrected evidence against cash was p ≈ .261. Each allocation recorded 25 unresolved legs across cost scenarios. Sizing changes exposure and cannot repair unvalidated signals.
- H1 delayed triangle quotes peaked at +2.26 bp raw, −42.66 bp after costs. J1 found two extremes per asset and zero 100 bp hurdle clearances. A one-bar delay reversed ETH mean narrowing. Quotes lack synchronized, executable multi-leg evidence. The large-move study also found zero marked account days reaching 3% despite frequent asset moves of that size.

## New experiments

| O1 policy | Mean bp | Double cost bp | Positive windows | Fills | Mean Brier |
|---|---:|---:|---:|---:|---:|
| Confirmed relative strength |8.825|−25.336|2/6|554|—|
| Regime-weighted 1/6/24h |3.408|.418|3/6|62|.253784|
| Training-selected products |5.744|4.584|2/6|52|.255989|

O1 applies one Holm family across the 18 policy tests. All adjusted p values were 1. The training prevalence benchmark was .250007. Horizon probabilities forecast different events, so their blend must be judged empirically against six-hour direction. Of 94 horizon alerts, 93 came in the first windows. Of 119 product alerts, 115 came there too. Training selected daily momentum interactions with RSI, expansion and volatility in both later windows for both assets. That stability did not rescue out-of-time calibration. The two-asset rotation is highly cost-sensitive. In 147 separate daily rotation episodes equal and target funding averaged +.006 and −.014 bp, changing to −.741 and −.124 under stress. Both had one unresolved normal and five stressed exits. Lower stress loss can arise simply from holding cash.

P1 fit log ETH on log BTC over 180 development days. Slope 2.165, residual statistic −1.688, empirical p .654 under 499 paired centered increment resamples. No evidence against this random-walk null. In the subsequent 80 days the mean shifted by −.70 fit standard deviations but there were zero sampled two-sigma starts. No convergence probability can be estimated. The zero-lag statistic and iid increment null miss volatility clustering. No hedge or short simulation.

Across 319 disjoint forecast starts per asset, six-hour variance QLIKE improved from .7813 to .7247 BTC and .9050 to .8160 ETH with EWMA. EWMA won only 157 BTC and 155 ETH individual comparisons. BTC rising/low-volume periods worsened and ETH falling/high-volume loss improved from 1.781 to 1.500. Treat this as a forecast lead, with no trading authorization.

Q1 had seven usable 15-minute starts of 96 on each asset before C. With positive imbalance, one of three BTC and zero of three ETH changes exceeded spread plus 30 bp. Zero of four remaining observations per asset cleared it. Missing coverage dominates. No historical queue reconstruction. M2 must wait for its eight precommitted weeks after C.

## S1 · which forecast improvements held up

S1 used the same 260 development days as P1. The archive hash, variance losses and win counts matched before evaluation. Each asset had 711 training returns and 319 later six-hour observations. For variance loss the comparison is rolling versus EWMA. For distribution and event scores it is a fixed empirical distribution versus EWMA-rescaled training returns. The event is a simple gain above 34 bp.

Positive reductions favor EWMA. Intervals are marginal 95% circular bootstrap percentiles for blocks of four and 28 observations. The adjusted p uses the larger one-sided p from the two block lengths and Holm correction across six comparisons. The last two columns omit the largest absolute difference or the 16 largest, respectively.

| Asset and loss | Mean reduction | 4 observations | 28 observations | Adjusted p | Drop one | Drop 5% |
|---|---:|---:|---:|---:|---:|---:|
| BTC QLIKE | .05664 | [−.00547, .13101] | [.00645, .11068] | .2559 | .04003 | −.01495 |
| BTC CRPS | .000122 | [.000029, .000212] | [.000053, .000208] | .0420 | .000132 | .000241 |
| BTC Brier | .00543 | [−.00360, .01402] | [−.00315, .01327] | .3523 | .00655 | .01856 |
| ETH QLIKE | .08895 | [.00686, .19065] | [.01938, .16806] | .2174 | .05775 | −.01451 |
| ETH CRPS | −.000121 | [−.000239, −.000008] | [−.000204, −.000031] | 1 | −.000104 | −.000022 |
| ETH Brier | −.00317 | [−.00705, .000256] | [−.00627, −.000065] | 1 | −.00248 | .000867 |

The apparent variance advantage on both assets reversed after excluding the largest 5% of differences. This sensitivity check illustrates the influence of extreme observations. The full sample remains primary. Neither variance comparison survived correction.

BTC continuous ranked probability score (CRPS) fell from .004561 to .004439. Only this comparison cleared .05 within the family. ETH rose from .009273 to .009394. Nominal 90% interval coverage fell from 95.61% to 86.52% on BTC and from 92.79% to 88.40% on ETH. Both scaled forecasts missed more observations than intended. Neither event score showed a corrected improvement. The reused development period and earlier examination of QLIKE make these exploratory findings. A separate pre-registered sample would be needed to assess reproducibility.

## T1 · why the two distribution scores diverged

Narrower intervals accounted for almost the entire BTC improvement. For 264 of 319 starts the scaled interval was less than 80% as wide as the empirical one. Those starts contributed +1.190 of the total +1.219 in CRPS reduction, expressed in basis points of simple return. On the same starts, forecasts of clearing 34 bp changed from 8.03 percentage points too high on average to 1.41 points too low. The tradeoff was 85.2% coverage on those starts.

ETH had just 146 such narrow intervals. Its estimated chance of clearing the hurdle was already 6.21 points too low on those starts. Scaling widened the shortfall to 10.47 points. All three width groups worsened CRPS. The 29 widened intervals alone accounted for −0.583 of the total −1.210 bp. The asset contrast persisted in both halves.

| Contribution to CRPS reduction, bp | Narrow | Similar | Wide | First half | Second half |
|---|---:|---:|---:|---:|---:|
| BTC | 1.190 | −0.007 | 0.036 | 0.828 | 0.391 |
| ETH | −0.346 | −0.281 | −0.583 | −0.525 | −0.685 |

The width and time partitions each sum to the overall change, up to rounding. A separate outcome split shows where the losses occurred. BTC gained 3.027 bp inside the scaled interval and lost 1.808 bp outside. ETH gained only 0.564 bp inside. Its 20 upper misses cost 1.209 bp and its 17 lower misses another 0.565 bp. These are retrospective loss decompositions. They neither identify an economic cause nor justify a filter that requires future outcomes.

## T2 and T3 · feature removal, horizon and disjoint replication

The table compares predictions of a lagged gain above 34 bp. Each loss difference is multiplied by 10,000. Positive in the full column favors the complete model over training prevalence. Positive in a removal column favors deleting that group from the full model. The two final columns are mean full-model simulated net returns in bp. T2 averages three equal-length folds. T3 is one separate, earlier archive. The regime veto remains fixed across all feature removals.

| Study | Asset | Hours | Full | Remove trend | Remove volatility | Remove activity | Remove relative | Net | Double cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| T2 | BTC | 1 | 62.02 | −1.27 | −37.76 | −5.15 | −1.92 | 2.61 | 1.37 |
| T2 | BTC | 6 | −0.41 | 12.74 | −16.57 | 3.16 | 6.48 | 4.26 | 0.56 |
| T2 | BTC | 24 | 38.47 | 16.82 | −10.92 | −21.40 | −34.05 | 27.13 | 21.15 |
| T2 | ETH | 1 | 27.14 | −6.91 | −24.77 | −6.29 | 0.36 | 8.37 | 6.13 |
| T2 | ETH | 6 | −69.68 | 9.40 | 1.18 | −2.93 | 25.88 | 26.03 | 21.14 |
| T2 | ETH | 24 | −51.39 | 38.36 | 26.41 | 19.37 | −25.82 | −4.86 | −15.08 |
| T3 | BTC | 1 | −9.12 | −9.09 | 8.77 | 9.57 | 22.36 | −11.90 | −28.09 |
| T3 | BTC | 6 | −51.19 | 0.16 | 26.50 | 12.07 | 69.58 | −0.77 | −12.45 |
| T3 | BTC | 24 | −453.44 | 8.23 | 131.06 | −29.31 | 374.07 | −2.56 | −3.48 |
| T3 | ETH | 1 | 72.83 | −3.99 | −76.02 | 2.31 | 11.41 | −11.04 | −7.40 |
| T3 | ETH | 6 | −5.99 | −24.85 | 13.19 | 0.19 | 51.26 | −16.47 | −33.86 |
| T3 | ETH | 24 | −237.18 | −22.63 | 69.48 | −19.81 | 95.22 | 29.72 | 13.98 |

One-hour ETH benefited from volatility inputs in both archives. Its full-model net result turned negative in replication. Removing relative features helped all six replication comparisons, especially 24-hour BTC, yet removing them hurt both 24-hour development comparisons. These patterns measure event prediction. They cannot explain S1 causally because the labels and estimators differ. Comparing raw losses across horizons would also conflate different event frequencies.

Of 90 development runs, 54 beat prevalence on Brier and 39 had positive returns at both costs. Eight beat all controls at both costs. Of 30 replication runs, nine beat prevalence, eight were positive at both costs and zero beat all controls at both costs. No run completed 20 baseline round trips. All 120 Holm-adjusted p-values were 1. No candidate passed. Cost stress can change which fills are feasible, so stressed results need not decrease monotonically.

The absolute standardized BTC/ETH log price ratio was smaller six hours later at 84 of 99 extreme development starts and 40 of 50 replication starts. The moving center and scale can themselves induce this contraction. There is no demonstrated stationary spread, neutral hedge or executable arbitrage.

## U1 · breadth and market rotation

Only 10 of 94 eligible quarter-hour boundaries had sufficient history on Dec 17. The 109 distinct additional USDT symbols include ADA, AVAX, DOGE and other crypto assets, alongside non-crypto and stable-value instruments admitted by the original scanner. Treat this as a mixed spot universe. The 596 symbol-start observations overlap across names and time. Just 342 had usable delayed outcomes. There were 88 additions across nine consecutive leader changes.

| Group | Ranked | Missing | Observed net bp | Double cost bp | Conservative hit rate |
|---|---:|---:|---:|---:|---:|
| Strongest fifth | 114 | 57 | −60.85 | −96.43 | 5.26% |
| Weakest fifth | 114 | 48 | −46.64 | −82.77 | 3.51% |
| Comparable markets | 596 | 254 | −47.72 | −82.63 | 4.36% |

Half the 66 observed laggards narrowed their relative gap. Counting all missing observations adversely gives 28.95%. These are changes in sampled last prices after proxy costs. Missing eligibility can bias observed means. No order proposals, inferred executions or scanner filter changes. Await U2 after C.

## Decision

Maintain the cash champion, immutable risk checks and original eligibility criteria. The ledger covers policy trials. Training-screen rejections, pure forecast ablations and quote arithmetic have no legitimate realized return or Sharpe. Their diagnostics are separate here. Family-wise corrections do not correct the entire adaptive research history. Neither the blocked diagnostics nor cross-platform replay substitutes for new data and independent replication.

## T2 and T3 gate reconciliation

The 120 evaluations cover 30 designs across four folds. Counts pool repeated variants and markets, not independent samples. Above means forecasts at least .55, safe excludes thin, abnormal or uncertain regimes. Trades are closed base-cost round trips. Wins require positive net beating all controls under both costs. Lower loss compares Brier to training prevalence.

| Block | Trials | Starts | Above | Safe | No fills | Trades | Max per trial | Lower loss | Wins | Best raw p across trials after worst block and cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| T2 1h |30|35190|52|45|20|22|4|29|0|.13293|
| T2 6h |30|5850|79|74|12|54|7|11|4|.10895|
| T2 24h |30|1440|118|118|2|144|15|14|4|.07946|
| T3 1h |10|18930|153|148|0|49|8|6|0|.42179|
| T3 6h |10|3150|143|143|1|76|16|3|0|.12694|
| T3 24h |10|780|77|77|1|70|13|0|0|.20940|

T2's 1h forecasts frequently improve average loss but only 45 of 35,190 starts generate eligible targets. All 36 zero-fill trials had zero eligible signals. Adjacent targets can extend a single position, and the replay can veto or miss fills. No trial reached 20 closed trades. None breached 5% drawdown or ended with inventory. T3 had 11 positive at base cost and eight positive at double cost, zero beating controls under both. The 24h predictive improvement vanished entirely in replication.

**Design defect.** With plus-one smoothing and 2,000 draws the first Holm step has a lower bound of 120/2001 = .05997. No possible T result could pass .05. Separately the best actual raw p was .07946 and every adjusted p was one. Preserve the sealed outcomes. No extra draws, reduced family, relaxed hurdle or refit. Future V preflight requires at least ten attainable tail ranks at the first Holm boundary. Family reconciliation now rejects duplicate or mismatched designs and invalid cost probabilities. Gate checks reject nonfinite inputs.

## V1 · temporal replication and independent arithmetic

Each 180-day block produced 315 nonoverlapping six-hour forecasts per model and asset. Positive numbers below mean lower Brier loss than that block's training prevalence, multiplied by 10,000. The interaction search includes single features. The relative benchmark always uses the log ratio z-score.

| Block | Asset | Selected feature | Search gain | Relative gain | Highest event probability across policies |
|---|---|---|---:|---:|---:|
| First | BTC | Correlation | 26.601 | 9.601 | .41748 |
| First | ETH | ATR fraction × correlation | −11.978 | −10.817 | .47159 |
| Second | BTC | Volume ratio × relative z-score | −25.857 | −26.680 | .36904 |
| Second | ETH | Correlation | −4.073 | −17.117 | .44897 |

Both first-block BTC gains reversed on the disjoint second block. Correlation entered three of four training selections but gave no repeatable gain. Strong pooling kept all probabilities below .55. There were zero signals, trades and net returns, and all p-values equal one. This is evidence of abstention only. No design can now pass every V block. The already registered future transfers measure stability on fresh data only. No threshold change, new optimization on either block or promotion.

The independent calculation starts from candles, rebuilds the winning feature by scalar correlations, verifies the median split, reconstructs probabilities by counting training outcomes and checks two cost paths. It shares feature definitions and the risk veto. Independent code and disjoint periods do not establish external replication.
