# Research leaderboard

Simulated spot research. Ordered by net result within each study, window and market. Only the cash reserve is approved. Positive rows remain experimental. See [failure analysis](FAILURE_ANALYSIS.md) for diagnostics, validation limits and untraded models.

A and B final rows use published holdout summaries. Other numeric folds show training boundary days for walk-forward validation. Grid and RL use development validation. D reports average isolated daily return and RL average episode return. Do not compound or compare unlike intervals. O1 horizon weights use a separate pre-test calibration window. T2 and T3 share one correction across 120 comparisons. T3 uses earlier, disjoint history. Its 120-day boundary refers to training on that archive.

Returns and drawdowns are percentages. Sharpe is per hourly observation, or per D episode. Profit factor uses closed trades only. A dash marks missing or undefined metrics. Holm p refers to within-family one-sided evidence against cash. Stress doubles modeled costs. B also changes the forecast hurdle.

| Study | OOS window | Market | Strategy | Architecture | Net % | Stress % | Sharpe | Max DD % | Profit factor | Holm p | Decision evidence |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| A | final | BTC/USDT | cash | Cash | 0.00000 | 0.00000 | — | 0.00000 | — | — | Approved reserve |
| A | final | BTC/USDT | hold | Risk-capped hold | -1.13959 | -1.22857 | -0.02350 | 2.12014 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Open exit |
| A | final | BTC/USDT | sma | 20-hour SMA | -1.57193 | -2.62022 | -0.05559 | 1.72683 | 0.41784 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Open exit |
| A | final | BTC/USDT | momentum | 10-hour momentum | -1.69024 | -2.57261 | -0.05952 | 1.90733 | 0.43109 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Open exit |
| A | final | ETH/USDT | cash | Cash | 0.00000 | 0.00000 | — | 0.00000 | — | — | Approved reserve |
| A | final | ETH/USDT | hold | Risk-capped hold | -1.51218 | -1.73865 | -0.02456 | 2.57414 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Open exit |
| A | final | ETH/USDT | momentum | 10-hour momentum | -2.06432 | -3.37416 | -0.05207 | 2.25627 | 0.48488 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Open exit |
| A | final | ETH/USDT | sma | 20-hour SMA | -2.39607 | -3.22514 | -0.06462 | 2.60925 | 0.35483 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Open exit |
| B | 180 | BTC/USDT | logistic | Logistic + ridge | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / No probability gain / Below control |
| B | 180 | BTC/USDT | forest | Random forest | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / No probability gain / Below control |
| B | 180 | BTC/USDT | equal | Equal blend | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / No probability gain / Below control |
| B | 180 | BTC/USDT | adaptive | Regime-weighted blend | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / No probability gain / Below control |
| B | 180 | ETH/USDT | logistic | Logistic + ridge | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / No probability gain / Below control |
| B | 180 | ETH/USDT | forest | Random forest | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / No probability gain / Below control |
| B | 180 | ETH/USDT | equal | Equal blend | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / No probability gain / Below control |
| B | 180 | ETH/USDT | adaptive | Regime-weighted blend | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / No probability gain / Below control |
| B | 240 | BTC/USDT | logistic | Logistic + ridge | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / Below control |
| B | 240 | BTC/USDT | forest | Random forest | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / Below control |
| B | 240 | BTC/USDT | equal | Equal blend | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / Below control |
| B | 240 | BTC/USDT | adaptive | Regime-weighted blend | 0.00000 | 0.00000 | — | 0.00000 | — | — | No fills / Stress nonpositive / Below control |
| B | 240 | ETH/USDT | forest | Random forest | -0.05253 | -0.06009 | -0.03581 | 0.05253 | 0.00000 | — | Negative even adding fees back / Stress nonpositive / No probability gain / Below control |
| B | 240 | ETH/USDT | logistic | Logistic + ridge | -0.09389 | 0.00000 | -0.04011 | 0.09389 | 0.00000 | — | Negative even adding fees back / Stress nonpositive / No probability gain / Below control |
| B | 240 | ETH/USDT | equal | Equal blend | -0.09389 | 0.00000 | -0.04011 | 0.09389 | 0.00000 | — | Negative even adding fees back / Stress nonpositive / No probability gain / Below control |
| B | 240 | ETH/USDT | adaptive | Regime-weighted blend | -0.09389 | 0.00000 | -0.04011 | 0.09389 | 0.00000 | — | Negative even adding fees back / Stress nonpositive / No probability gain / Below control |
| B | final | BTC/USDT | equal | Equal blend | -0.10386 | -0.14092 | -0.01217 | 0.21111 | 0.39260 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence / Below control |
| B | final | BTC/USDT | adaptive | Regime-weighted blend | -0.10386 | -0.14092 | -0.01217 | 0.21111 | 0.39260 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence / Below control |
| B | final | BTC/USDT | forest | Random forest | -0.15253 | -0.23583 | -0.01959 | 0.20138 | 0.10938 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence / Below control |
| B | final | BTC/USDT | logistic | Logistic + ridge | -0.37472 | -0.19107 | -0.03716 | 0.51845 | 0.32446 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence / Below control |
| B | final | ETH/USDT | forest | Random forest | -0.03555 | -0.05975 | -0.02483 | 0.04084 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Below control |
| B | final | ETH/USDT | logistic | Logistic + ridge | -0.08367 | -0.27118 | -0.00569 | 0.24583 | 0.85038 | 1.00000 | Fee-sensitive loss / Stress nonpositive / No probability gain / Weak evidence / Below control |
| B | final | ETH/USDT | equal | Equal blend | -0.19593 | -0.16012 | -0.02811 | 0.20594 | 0.14324 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Below control |
| B | final | ETH/USDT | adaptive | Regime-weighted blend | -0.19593 | -0.16012 | -0.02811 | 0.20594 | 0.14324 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence / Below control |
| D | final daily | BTC + ETH | minimum_variance | Daily funding | 0.02118 | 0.01116 | 0.18435 | — | — | 0.26087 | 25 unresolved legs across costs / Weak evidence versus controls |
| D | final daily | BTC + ETH | parity | Daily funding | 0.01952 | 0.00919 | 0.16101 | — | — | 0.30985 | 25 unresolved legs across costs / Weak evidence versus controls |
| D | final daily | BTC + ETH | equal | Daily funding | 0.01918 | 0.00877 | 0.15538 | — | — | — | 25 unresolved legs across costs / Control |
| D | final daily | BTC + ETH | target | Daily funding | 0.00384 | 0.00194 | 0.16111 | — | — | 0.30985 | 25 unresolved legs across costs / Weak evidence versus controls |
| E1 | 110 | BTC/USDT | hold | Risk-capped hold | 0.97536 | 0.88459 | 0.03136 | 0.86104 | 0.00000 | — | Open exit |
| E1 | 110 | BTC/USDT | compact | Compact logistic | 0.34758 | 0.23435 | 0.03970 | 0.18041 | 2.47860 | 1.00000 | No probability gain / Weak evidence |
| E1 | 110 | BTC/USDT | full | Logistic, 15 features | 0.21929 | 0.05278 | 0.02271 | 0.27334 | 1.68213 | 1.00000 | No probability gain / Weak evidence |
| E1 | 110 | BTC/USDT | blend | Probability blend | 0.18802 | 0.08204 | 0.02184 | 0.27569 | 1.89865 | 1.00000 | No probability gain / Weak evidence |
| E1 | 110 | BTC/USDT | cash | Cash | 0.00000 | 0.00000 | — | 0.00000 | — | — | Approved reserve |
| E1 | 110 | BTC/USDT | extra | Extra trees | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| E1 | 110 | BTC/USDT | sma | 20-hour SMA | -0.03653 | -0.40085 | -0.00153 | 0.62382 | 0.98735 | — | Fee-sensitive loss / Stress nonpositive / Open exit |
| E1 | 110 | BTC/USDT | compression | Volatility breakout | -0.23648 | -0.36315 | -0.04909 | 0.29502 | 0.24247 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 110 | BTC/USDT | momentum | 10-hour momentum | -0.36958 | -1.00161 | -0.01673 | 0.64617 | 0.82850 | — | Fee-sensitive loss / Stress nonpositive |
| E1 | 110 | BTC/USDT | pullback | Trend pullback | -0.41613 | -0.73770 | -0.08008 | 0.42250 | 0.30739 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 110 | BTC/USDT | dislocation | Log spread reversal | -0.49729 | -0.75370 | -0.07325 | 0.49729 | 0.32691 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 110 | ETH/USDT | hold | Risk-capped hold | 2.25210 | 2.06167 | 0.03755 | 1.80873 | 0.00000 | — | Open exit |
| E1 | 110 | ETH/USDT | momentum | 10-hour momentum | 1.79347 | 0.72339 | 0.04530 | 0.92118 | 1.74957 | — | Development only |
| E1 | 110 | ETH/USDT | sma | 20-hour SMA | 1.36501 | 0.67016 | 0.03475 | 0.75179 | 1.60102 | — | Development only |
| E1 | 110 | ETH/USDT | full | Logistic, 15 features | 0.47037 | 0.28706 | 0.01901 | 0.42021 | 1.58771 | 1.00000 | No probability gain / Weak evidence |
| E1 | 110 | ETH/USDT | blend | Probability blend | 0.16041 | 0.11974 | 0.01009 | 0.43360 | 1.39325 | 1.00000 | No probability gain / Weak evidence |
| E1 | 110 | ETH/USDT | compact | Compact logistic | 0.00382 | 0.02415 | 0.00030 | 0.51726 | 1.00893 | 1.00000 | No probability gain / Weak evidence |
| E1 | 110 | ETH/USDT | cash | Cash | 0.00000 | 0.00000 | — | 0.00000 | — | — | Approved reserve |
| E1 | 110 | ETH/USDT | extra | Extra trees | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| E1 | 110 | ETH/USDT | compression | Volatility breakout | -0.04666 | -0.17509 | -0.01200 | 0.09032 | 0.55225 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| E1 | 110 | ETH/USDT | dislocation | Log spread reversal | -0.32525 | -1.58505 | -0.01108 | 0.98966 | 0.89501 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| E1 | 110 | ETH/USDT | pullback | Trend pullback | -0.73145 | -1.09349 | -0.09328 | 0.73519 | 0.18056 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 160 | BTC/USDT | hold | Risk-capped hold | 0.25161 | 0.20103 | 0.01137 | 0.63309 | 0.00000 | — | Open exit |
| E1 | 160 | BTC/USDT | cash | Cash | 0.00000 | 0.00000 | — | 0.00000 | — | — | Approved reserve |
| E1 | 160 | BTC/USDT | dislocation | Log spread reversal | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 160 | BTC/USDT | compact | Compact logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 160 | BTC/USDT | full | Logistic, 15 features | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 160 | BTC/USDT | extra | Extra trees | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 160 | BTC/USDT | blend | Probability blend | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 160 | BTC/USDT | compression | Volatility breakout | -0.12264 | -0.16199 | -0.05826 | 0.12264 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 160 | BTC/USDT | pullback | Trend pullback | -0.12690 | -0.35433 | -0.02185 | 0.37249 | 0.70553 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| E1 | 160 | BTC/USDT | sma | 20-hour SMA | -0.57342 | -1.10508 | -0.03745 | 0.86346 | 0.64268 | — | Fee-sensitive loss / Stress nonpositive / Open exit |
| E1 | 160 | BTC/USDT | momentum | 10-hour momentum | -0.80308 | -1.08886 | -0.05213 | 0.94514 | 0.51037 | — | Negative even adding fees back / Stress nonpositive / Open exit |
| E1 | 160 | ETH/USDT | full | Logistic, 15 features | 0.03562 | 0.01862 | 0.02308 | 0.00855 | — | 1.00000 | No probability gain / Weak evidence |
| E1 | 160 | ETH/USDT | compact | Compact logistic | 0.03411 | 0.00064 | 0.02621 | 0.01479 | — | 1.00000 | No probability gain / Weak evidence |
| E1 | 160 | ETH/USDT | cash | Cash | 0.00000 | 0.00000 | — | 0.00000 | — | — | Approved reserve |
| E1 | 160 | ETH/USDT | extra | Extra trees | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 160 | ETH/USDT | blend | Probability blend | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 160 | ETH/USDT | compression | Volatility breakout | -0.01163 | -0.14584 | -0.00159 | 0.24110 | 0.95956 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| E1 | 160 | ETH/USDT | hold | Risk-capped hold | -0.06036 | -0.12619 | -0.00122 | 1.39714 | 0.00000 | — | Fee-sensitive loss / Stress nonpositive / Open exit |
| E1 | 160 | ETH/USDT | pullback | Trend pullback | -0.28728 | -0.50729 | -0.05172 | 0.28945 | 0.37434 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 160 | ETH/USDT | sma | 20-hour SMA | -0.36239 | -0.86667 | -0.01298 | 0.86525 | 0.82675 | — | Fee-sensitive loss / Stress nonpositive / Open exit |
| E1 | 160 | ETH/USDT | momentum | 10-hour momentum | -0.65800 | -1.20243 | -0.02345 | 1.19429 | 0.74531 | — | Fee-sensitive loss / Stress nonpositive |
| E1 | 160 | ETH/USDT | dislocation | Log spread reversal | -2.43657 | -3.13924 | -0.10577 | 2.67615 | 0.37263 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 210 | BTC/USDT | hold | Risk-capped hold | 0.38788 | 0.37057 | 0.01863 | 0.52379 | — | — | Open exit |
| E1 | 210 | BTC/USDT | cash | Cash | 0.00000 | 0.00000 | — | 0.00000 | — | — | Approved reserve |
| E1 | 210 | BTC/USDT | dislocation | Log spread reversal | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 210 | BTC/USDT | compact | Compact logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 210 | BTC/USDT | full | Logistic, 15 features | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 210 | BTC/USDT | extra | Extra trees | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| E1 | 210 | BTC/USDT | blend | Probability blend | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 210 | BTC/USDT | compression | Volatility breakout | -0.13236 | -0.18442 | -0.09976 | 0.13236 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 210 | BTC/USDT | sma | 20-hour SMA | -0.14120 | -0.48494 | -0.01003 | 0.59956 | 0.83548 | — | Fee-sensitive loss / Stress nonpositive / Open exit |
| E1 | 210 | BTC/USDT | momentum | 10-hour momentum | -0.38693 | -0.91998 | -0.02759 | 0.79143 | 0.65101 | — | Fee-sensitive loss / Stress nonpositive / Open exit |
| E1 | 210 | BTC/USDT | pullback | Trend pullback | -0.42400 | -0.65201 | -0.11520 | 0.44101 | 0.09415 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| E1 | 210 | ETH/USDT | hold | Risk-capped hold | 4.49399 | 4.46974 | 0.07220 | 1.30148 | — | — | Open exit |
| E1 | 210 | ETH/USDT | momentum | 10-hour momentum | 2.48551 | 1.89171 | 0.07303 | 0.52238 | 1.93002 | — | Open exit |
| E1 | 210 | ETH/USDT | sma | 20-hour SMA | 2.10256 | 1.44302 | 0.06063 | 0.71439 | 1.72204 | — | Open exit |
| E1 | 210 | ETH/USDT | cash | Cash | 0.00000 | 0.00000 | — | 0.00000 | — | — | Approved reserve |
| E1 | 210 | ETH/USDT | dislocation | Log spread reversal | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| E1 | 210 | ETH/USDT | compact | Compact logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| E1 | 210 | ETH/USDT | full | Logistic, 15 features | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| E1 | 210 | ETH/USDT | extra | Extra trees | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| E1 | 210 | ETH/USDT | blend | Probability blend | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| E1 | 210 | ETH/USDT | compression | Volatility breakout | -0.05082 | -0.12213 | -0.01106 | 0.10885 | 0.74107 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| E1 | 210 | ETH/USDT | pullback | Trend pullback | -0.24332 | -0.63185 | -0.02756 | 0.38129 | 0.66841 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | revert | Volume ≥ 0.8× + relative | -0.19292 | -0.48750 | -0.02551 | 0.33262 | 0.49072 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | breakout | Volume ≥ 0.8× + relative | -0.26990 | -0.47635 | -0.05596 | 0.27727 | 0.19775 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | breakout | Volume ≥ 1.2× + relative | -0.26990 | -0.47635 | -0.05596 | 0.27727 | 0.19775 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | revert | Volume ≥ 0.8× | -0.31384 | -0.51780 | -0.03136 | 0.37919 | 0.44881 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | revert | Volume ≥ 1.2× | -0.31707 | -0.51439 | -0.05038 | 0.36283 | 0.23891 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | revert | Volume ≥ 1.2× + relative | -0.34591 | -0.42589 | -0.05821 | 0.35939 | 0.17796 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | breakout | Volume ≥ 1.2× | -0.35973 | -0.65915 | -0.06809 | 0.35973 | 0.19002 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | breakout | Volume ≥ 0.8× | -0.39665 | -0.68505 | -0.07442 | 0.39665 | 0.17543 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | trend | Volume ≥ 0.8× + relative | -0.50961 | -0.86026 | -0.04230 | 0.60296 | 0.47097 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | trend | Volume ≥ 1.2× + relative | -0.62685 | -0.84816 | -0.06672 | 0.62685 | 0.31778 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | trend | Volume ≥ 0.8× | -0.79374 | -1.33372 | -0.05244 | 0.86958 | 0.51206 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | BTC/USDT | trend | Volume ≥ 1.2× | -0.83926 | -1.37980 | -0.07619 | 0.88345 | 0.34516 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | trend | Volume ≥ 0.8× + relative | 0.56501 | 0.25345 | 0.02179 | 0.54725 | 1.33279 | 1.00000 | Weak evidence |
| Grid | validation | ETH/USDT | trend | Volume ≥ 1.2× + relative | 0.40594 | -0.15139 | 0.02210 | 0.30604 | 1.38963 | 1.00000 | Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | trend | Volume ≥ 0.8× | 0.12106 | -0.43121 | 0.00429 | 1.02433 | 1.05013 | 1.00000 | Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | revert | Volume ≥ 1.2× + relative | -0.01271 | -0.00731 | -0.03592 | 0.01271 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | revert | Volume ≥ 1.2× | -0.02698 | -0.08273 | -0.00283 | 0.34689 | 0.94428 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | breakout | Volume ≥ 1.2× + relative | -0.03252 | -0.24686 | -0.00493 | 0.12260 | 0.86645 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | revert | Volume ≥ 0.8× + relative | -0.08865 | -0.11880 | -0.04293 | 0.10278 | 0.19592 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | breakout | Volume ≥ 0.8× + relative | -0.09401 | -0.26675 | -0.01371 | 0.18403 | 0.69173 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | breakout | Volume ≥ 1.2× | -0.09457 | -0.42845 | -0.01215 | 0.18996 | 0.75373 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | breakout | Volume ≥ 0.8× | -0.15601 | -0.44831 | -0.01947 | 0.25135 | 0.64971 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | trend | Volume ≥ 1.2× | -0.23713 | -0.97486 | -0.01094 | 0.80320 | 0.86617 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| Grid | validation | ETH/USDT | revert | Volume ≥ 0.8× | -0.32439 | -0.44181 | -0.02877 | 0.49947 | 0.64207 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| I1 | 110 | BTC/USDT | gru | GRU, 8 units | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| I1 | 110 | BTC/USDT | lstm | LSTM, 8 units | -0.01885 | -0.03556 | -0.04099 | 0.01885 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 110 | BTC/USDT | hist | Histogram boosting | -0.23233 | -0.44321 | -0.02420 | 0.33264 | 0.41785 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 110 | ETH/USDT | gru | GRU, 8 units | 0.04954 | 0.01616 | 0.00939 | 0.06522 | 1.85218 | 1.00000 | Weak evidence |
| I1 | 110 | ETH/USDT | lstm | LSTM, 8 units | 0.04364 | 0.02706 | 0.01529 | 0.02079 | — | 1.00000 | No probability gain / Weak evidence |
| I1 | 110 | ETH/USDT | hist | Histogram boosting | -0.19021 | -0.32263 | -0.01043 | 0.59902 | 0.68945 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 160 | BTC/USDT | hist | Histogram boosting | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 160 | BTC/USDT | gru | GRU, 8 units | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| I1 | 160 | BTC/USDT | lstm | LSTM, 8 units | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 160 | ETH/USDT | hist | Histogram boosting | 0.06330 | 0.04632 | 0.03567 | 0.00855 | — | 1.00000 | No probability gain / Weak evidence |
| I1 | 160 | ETH/USDT | gru | GRU, 8 units | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| I1 | 160 | ETH/USDT | lstm | LSTM, 8 units | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 210 | BTC/USDT | hist | Histogram boosting | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 210 | BTC/USDT | gru | GRU, 8 units | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 210 | BTC/USDT | lstm | LSTM, 8 units | -0.02946 | -0.07948 | -0.02756 | 0.02946 | 0.08471 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 210 | ETH/USDT | hist | Histogram boosting | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 210 | ETH/USDT | lstm | LSTM, 8 units | -0.06424 | -0.14731 | -0.02096 | 0.08527 | 0.20298 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| I1 | 210 | ETH/USDT | gru | GRU, 8 units | -0.11580 | -0.30554 | -0.01667 | 0.19090 | 0.58276 | 1.00000 | Fee-sensitive loss / Stress nonpositive / No probability gain / Weak evidence |
| K1 | 110 | BTC/USDT | search | Evolved threshold | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | Abstained after training |
| K1 | 110 | ETH/USDT | search | Evolved threshold | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | Abstained after training |
| K1 | 160 | BTC/USDT | search | Evolved threshold | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | Abstained after training |
| K1 | 160 | ETH/USDT | search | Evolved threshold | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | Abstained after training |
| K1 | 210 | BTC/USDT | search | Evolved threshold | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | Abstained after training |
| K1 | 210 | ETH/USDT | search | Evolved threshold | -0.09959 | -0.41319 | -0.00684 | 0.59837 | 0.89261 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| O1 | 110 | BTC/USDT | products | Logistic + 3 training interactions | 0.13988 | 0.00853 | 0.01384 | 0.27334 | 1.43520 | 1.00000 | No probability gain / Weak evidence |
| O1 | 110 | BTC/USDT | horizons | Regime logistic 1/6/24h | 0.08604 | -0.05291 | 0.00877 | 0.36057 | 1.25647 | 1.00000 | Stress nonpositive / No probability gain / Weak evidence |
| O1 | 110 | BTC/USDT | rotation | Relative strength 6h + 24h | -0.41326 | -0.69024 | -0.04211 | 0.56180 | 0.37802 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| O1 | 110 | ETH/USDT | rotation | Relative strength 6h + 24h | 0.98749 | 0.54516 | 0.03726 | 0.40630 | 1.81053 | 1.00000 | Weak evidence |
| O1 | 110 | ETH/USDT | products | Logistic + 3 training interactions | 0.21154 | 0.26119 | 0.00895 | 0.51698 | 1.26661 | 1.00000 | No probability gain / Weak evidence |
| O1 | 110 | ETH/USDT | horizons | Regime logistic 1/6/24h | 0.09714 | 0.07356 | 0.00715 | 0.37660 | 1.15959 | 1.00000 | No probability gain / Weak evidence |
| O1 | 160 | BTC/USDT | horizons | Regime logistic 1/6/24h | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| O1 | 160 | BTC/USDT | products | Logistic + 3 training interactions | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| O1 | 160 | BTC/USDT | rotation | Relative strength 6h + 24h | -0.40254 | -0.44658 | -0.05287 | 0.51334 | 0.43137 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| O1 | 160 | ETH/USDT | horizons | Regime logistic 1/6/24h | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| O1 | 160 | ETH/USDT | products | Logistic + 3 training interactions | -0.00676 | 0.00533 | -0.00333 | 0.05450 | 0.85344 | 1.00000 | Fee-sensitive loss / No probability gain / Weak evidence |
| O1 | 160 | ETH/USDT | rotation | Relative strength 6h + 24h | -0.51078 | -1.08025 | -0.02717 | 0.59034 | 0.71793 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| O1 | 210 | BTC/USDT | horizons | Regime logistic 1/6/24h | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| O1 | 210 | BTC/USDT | products | Logistic + 3 training interactions | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| O1 | 210 | BTC/USDT | rotation | Relative strength 6h + 24h | -0.04443 | -0.08568 | -0.00866 | 0.17732 | 0.82608 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| O1 | 210 | ETH/USDT | rotation | Relative strength 6h + 24h | 0.91303 | 0.23741 | 0.04046 | 0.38468 | 1.59398 | 1.00000 | Weak evidence |
| O1 | 210 | ETH/USDT | horizons | Regime logistic 1/6/24h | 0.02130 | 0.00445 | 0.02008 | 0.00845 | — | 1.00000 | No probability gain / Weak evidence |
| O1 | 210 | ETH/USDT | products | Logistic + 3 training interactions | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| RL | validation | BTC/USDT | agent | Monte Carlo bandit | 0.00000 | 0.00000 | — | — | — | — | No improvement over cash |
| RL | validation | ETH/USDT | agent | Monte Carlo bandit | 0.00000 | 0.00000 | — | — | — | — | No improvement over cash |
| T2 | 110 | BTC/USDT | 24h-full | Lagged open logistic | 0.71957 | 0.57529 | 0.04191 | 0.35069 | 3.85009 | 1.00000 | Weak evidence |
| T2 | 110 | BTC/USDT | 24h-without-activity | Lagged open logistic | 0.65367 | 0.50957 | 0.03902 | 0.35069 | 3.58905 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | BTC/USDT | 24h-without-volatility | Lagged open logistic | 0.52233 | 0.42267 | 0.03002 | 0.38261 | 2.16641 | 1.00000 | Weak evidence |
| T2 | 110 | BTC/USDT | 24h-without-trend | Lagged open logistic | 0.42026 | 0.29372 | 0.02651 | 0.35069 | 2.66455 | 1.00000 | Weak evidence |
| T2 | 110 | BTC/USDT | 6h-without-relative | Lagged open logistic | 0.23246 | 0.19845 | 0.03471 | 0.10448 | 195.63044 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | BTC/USDT | 6h-without-activity | Lagged open logistic | 0.09278 | 0.01545 | 0.01295 | 0.15418 | 1.60179 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | BTC/USDT | 6h-full | Lagged open logistic | 0.09159 | -0.00256 | 0.01272 | 0.15418 | 1.58950 | 1.00000 | Stress nonpositive / No probability gain / Weak evidence |
| T2 | 110 | BTC/USDT | 1h-full | Lagged open logistic | 0.07824 | 0.04101 | 0.01604 | 0.08160 | — | 1.00000 | Weak evidence |
| T2 | 110 | BTC/USDT | 1h-without-trend | Lagged open logistic | 0.07824 | 0.04101 | 0.01604 | 0.08160 | — | 1.00000 | Weak evidence |
| T2 | 110 | BTC/USDT | 1h-without-relative | Lagged open logistic | 0.07824 | 0.04101 | 0.01604 | 0.08160 | — | 1.00000 | Weak evidence |
| T2 | 110 | BTC/USDT | 6h-without-trend | Lagged open logistic | 0.02510 | -0.02509 | 0.00256 | 0.31790 | 1.10680 | 1.00000 | Stress nonpositive / No probability gain / Weak evidence |
| T2 | 110 | BTC/USDT | 1h-without-activity | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 110 | BTC/USDT | 24h-without-relative | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 110 | BTC/USDT | 1h-without-volatility | Lagged open logistic | -0.00458 | -0.03813 | -0.00153 | 0.06292 | 0.92714 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| T2 | 110 | BTC/USDT | 6h-without-volatility | Lagged open logistic | -0.08133 | -0.14810 | -0.00895 | 0.31790 | 0.65573 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 24h-without-trend | Lagged open logistic | 1.36277 | 1.20891 | 0.04839 | 0.61151 | 3.38184 | 1.00000 | Weak evidence |
| T2 | 110 | ETH/USDT | 24h-without-activity | Lagged open logistic | 0.81935 | 0.61401 | 0.02754 | 0.85272 | 1.69534 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 6h-full | Lagged open logistic | 0.61132 | 0.48187 | 0.02545 | 0.52589 | 2.38132 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 6h-without-activity | Lagged open logistic | 0.61132 | 0.48187 | 0.02545 | 0.52589 | 2.38132 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 24h-without-relative | Lagged open logistic | 0.54727 | 0.47964 | 0.02253 | 0.52589 | 2.23660 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 6h-without-trend | Lagged open logistic | 0.52648 | 0.36375 | 0.02128 | 0.53792 | 1.85355 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 24h-without-volatility | Lagged open logistic | 0.52478 | 0.38784 | 0.01923 | 0.58585 | 1.65415 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 1h-without-trend | Lagged open logistic | 0.31873 | 0.26828 | 0.04388 | 0.06658 | — | 1.00000 | Weak evidence |
| T2 | 110 | ETH/USDT | 1h-full | Lagged open logistic | 0.25114 | 0.18394 | 0.03438 | 0.09818 | 7.71024 | 1.00000 | Weak evidence |
| T2 | 110 | ETH/USDT | 1h-without-activity | Lagged open logistic | 0.24665 | 0.21324 | 0.03584 | 0.06089 | — | 1.00000 | Weak evidence |
| T2 | 110 | ETH/USDT | 1h-without-relative | Lagged open logistic | 0.22534 | 0.19176 | 0.03245 | 0.06089 | — | 1.00000 | Weak evidence |
| T2 | 110 | ETH/USDT | 24h-full | Lagged open logistic | 0.19680 | 0.01056 | 0.00711 | 0.85272 | 1.16721 | 1.00000 | No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 1h-without-volatility | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 6h-without-relative | Lagged open logistic | -0.13288 | -0.26028 | -0.00751 | 0.52589 | 0.69976 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 110 | ETH/USDT | 6h-without-volatility | Lagged open logistic | -0.15113 | -0.29315 | -0.00893 | 0.61138 | 0.66733 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 160 | BTC/USDT | 24h-without-activity | Lagged open logistic | 0.21472 | 0.18434 | 0.05655 | 0.05377 | — | 1.00000 | Weak evidence |
| T2 | 160 | BTC/USDT | 24h-without-trend | Lagged open logistic | 0.17213 | 0.15849 | 0.05166 | 0.05377 | — | 1.00000 | Weak evidence |
| T2 | 160 | BTC/USDT | 24h-without-volatility | Lagged open logistic | 0.16164 | 0.10719 | 0.01853 | 0.26579 | 1.47093 | 1.00000 | Weak evidence |
| T2 | 160 | BTC/USDT | 24h-full | Lagged open logistic | 0.11766 | 0.09670 | 0.01545 | 0.26579 | 1.40095 | 1.00000 | Weak evidence |
| T2 | 160 | BTC/USDT | 24h-without-relative | Lagged open logistic | 0.06330 | 0.04651 | 0.02534 | 0.03657 | — | 1.00000 | Weak evidence |
| T2 | 160 | BTC/USDT | 6h-full | Lagged open logistic | 0.03619 | 0.01944 | 0.02008 | 0.01899 | — | 1.00000 | Weak evidence |
| T2 | 160 | BTC/USDT | 6h-without-trend | Lagged open logistic | 0.03619 | 0.01944 | 0.02008 | 0.01899 | — | 1.00000 | Weak evidence |
| T2 | 160 | BTC/USDT | 6h-without-volatility | Lagged open logistic | 0.03619 | 0.01944 | 0.02008 | 0.01899 | — | 1.00000 | Weak evidence |
| T2 | 160 | BTC/USDT | 1h-without-volatility | Lagged open logistic | 0.00708 | -0.00962 | 0.00600 | 0.01458 | — | 1.00000 | Stress nonpositive / Weak evidence |
| T2 | 160 | BTC/USDT | 1h-full | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | BTC/USDT | 1h-without-trend | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | BTC/USDT | 1h-without-activity | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | BTC/USDT | 1h-without-relative | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | BTC/USDT | 6h-without-activity | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | BTC/USDT | 6h-without-relative | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | ETH/USDT | 6h-without-relative | Lagged open logistic | 0.22994 | 0.21595 | 0.04396 | 0.07441 | 17.17158 | 1.00000 | Weak evidence |
| T2 | 160 | ETH/USDT | 24h-without-volatility | Lagged open logistic | 0.22807 | 0.21354 | 0.03285 | 0.10431 | — | 1.00000 | Weak evidence |
| T2 | 160 | ETH/USDT | 6h-without-activity | Lagged open logistic | 0.18495 | 0.15109 | 0.04132 | 0.04160 | — | 1.00000 | Weak evidence |
| T2 | 160 | ETH/USDT | 6h-full | Lagged open logistic | 0.16960 | 0.15244 | 0.04018 | 0.04160 | — | 1.00000 | Weak evidence |
| T2 | 160 | ETH/USDT | 24h-without-trend | Lagged open logistic | 0.14458 | 0.11125 | 0.02447 | 0.09084 | — | 1.00000 | Weak evidence |
| T2 | 160 | ETH/USDT | 24h-without-activity | Lagged open logistic | 0.14458 | 0.11125 | 0.02447 | 0.09084 | — | 1.00000 | Weak evidence |
| T2 | 160 | ETH/USDT | 24h-full | Lagged open logistic | 0.11021 | 0.08894 | 0.01579 | 0.13444 | 4.20614 | 1.00000 | Weak evidence |
| T2 | 160 | ETH/USDT | 6h-without-volatility | Lagged open logistic | 0.09316 | 0.05968 | 0.03498 | 0.03350 | — | 1.00000 | Weak evidence |
| T2 | 160 | ETH/USDT | 1h-full | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | ETH/USDT | 1h-without-trend | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | ETH/USDT | 1h-without-volatility | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | ETH/USDT | 1h-without-activity | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | ETH/USDT | 1h-without-relative | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | ETH/USDT | 6h-without-trend | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 160 | ETH/USDT | 24h-without-relative | Lagged open logistic | -0.14070 | -0.14806 | -0.01618 | 0.36262 | 0.50609 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | BTC/USDT | 1h-without-relative | Lagged open logistic | 0.02355 | -0.01627 | 0.01384 | 0.02616 | — | 1.00000 | Stress nonpositive / Weak evidence |
| T2 | 210 | BTC/USDT | 1h-full | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | BTC/USDT | 1h-without-trend | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | BTC/USDT | 1h-without-volatility | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | BTC/USDT | 1h-without-activity | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | BTC/USDT | 6h-full | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | BTC/USDT | 6h-without-trend | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | BTC/USDT | 6h-without-volatility | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | BTC/USDT | 6h-without-activity | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | BTC/USDT | 6h-without-relative | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | BTC/USDT | 24h-without-relative | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | BTC/USDT | 24h-full | Lagged open logistic | -0.02337 | -0.03754 | -0.01121 | 0.07733 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | BTC/USDT | 24h-without-volatility | Lagged open logistic | -0.02337 | -0.03754 | -0.01121 | 0.07733 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | BTC/USDT | 24h-without-activity | Lagged open logistic | -0.02337 | -0.03754 | -0.01121 | 0.07733 | 0.00000 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | BTC/USDT | 24h-without-trend | Lagged open logistic | -0.06686 | -0.07711 | -0.01248 | 0.19124 | 0.46528 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 24h-without-relative | Lagged open logistic | 0.06630 | 0.04939 | 0.02064 | 0.08538 | — | 1.00000 | No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 6h-without-relative | Lagged open logistic | 0.02192 | 0.00505 | 0.01628 | 0.01681 | — | 1.00000 | No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 1h-full | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | ETH/USDT | 1h-without-trend | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | ETH/USDT | 1h-without-volatility | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | ETH/USDT | 1h-without-activity | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | ETH/USDT | 1h-without-relative | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| T2 | 210 | ETH/USDT | 6h-full | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 6h-without-trend | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 6h-without-volatility | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 6h-without-activity | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 24h-without-trend | Lagged open logistic | -0.22504 | -0.34139 | -0.01956 | 0.56270 | 0.58522 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 24h-without-activity | Lagged open logistic | -0.44002 | -0.52253 | -0.05172 | 0.53852 | 0.13907 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 24h-full | Lagged open logistic | -0.45269 | -0.55176 | -0.04695 | 0.66677 | 0.13569 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T2 | 210 | ETH/USDT | 24h-without-volatility | Lagged open logistic | -0.45269 | -0.55176 | -0.04695 | 0.66677 | 0.13569 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 1h-without-activity | Lagged open logistic | 0.04144 | 0.00758 | 0.00430 | 0.13565 | 1.99239 | 1.00000 | Weak evidence |
| T3 | 120 | BTC/USDT | 24h-without-trend | Lagged open logistic | 0.03906 | 0.04652 | 0.00306 | 0.23124 | 1.19792 | 1.00000 | No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 6h-without-activity | Lagged open logistic | 0.03030 | -0.08653 | 0.00271 | 0.17949 | 1.19678 | 1.00000 | Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 24h-without-relative | Lagged open logistic | 0.01655 | 0.00148 | 0.00151 | 0.18727 | 1.16243 | 1.00000 | No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 6h-without-volatility | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 24h-without-volatility | Lagged open logistic | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 6h-full | Lagged open logistic | -0.00766 | -0.12446 | -0.00065 | 0.19806 | 0.95486 | 1.00000 | Fee-sensitive loss / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 24h-full | Lagged open logistic | -0.02562 | -0.03479 | -0.00188 | 0.23124 | 0.90225 | 1.00000 | Fee-sensitive loss / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 24h-without-activity | Lagged open logistic | -0.02562 | -0.03479 | -0.00188 | 0.23124 | 0.90225 | 1.00000 | Fee-sensitive loss / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 1h-without-relative | Lagged open logistic | -0.03414 | -0.16286 | -0.00304 | 0.19028 | 0.79060 | 1.00000 | Fee-sensitive loss / Stress nonpositive / Weak evidence |
| T3 | 120 | BTC/USDT | 1h-without-volatility | Lagged open logistic | -0.04793 | -0.16024 | -0.00925 | 0.08969 | 0.48778 | 1.00000 | Fee-sensitive loss / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 1h-without-trend | Lagged open logistic | -0.04864 | -0.17722 | -0.00433 | 0.17766 | 0.72599 | 1.00000 | Fee-sensitive loss / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 6h-without-trend | Lagged open logistic | -0.04968 | -0.11648 | -0.00472 | 0.17926 | 0.64321 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 1h-full | Lagged open logistic | -0.11903 | -0.28088 | -0.01042 | 0.24795 | 0.51985 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | BTC/USDT | 6h-without-relative | Lagged open logistic | -0.15644 | -0.22305 | -0.01649 | 0.19617 | 0.11082 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| T3 | 120 | ETH/USDT | 24h-without-trend | Lagged open logistic | 0.59445 | 0.40269 | 0.02784 | 0.29438 | 2.30540 | 1.00000 | No probability gain / Weak evidence |
| T3 | 120 | ETH/USDT | 24h-without-relative | Lagged open logistic | 0.41824 | 0.29295 | 0.02384 | 0.25760 | 1.85418 | 1.00000 | No probability gain / Weak evidence |
| T3 | 120 | ETH/USDT | 24h-without-activity | Lagged open logistic | 0.33738 | 0.19165 | 0.01655 | 0.37750 | 1.68460 | 1.00000 | No probability gain / Weak evidence |
| T3 | 120 | ETH/USDT | 24h-full | Lagged open logistic | 0.29720 | 0.13982 | 0.01415 | 0.32309 | 1.65318 | 1.00000 | No probability gain / Weak evidence |
| T3 | 120 | ETH/USDT | 6h-without-volatility | Lagged open logistic | 0.09836 | 0.07776 | 0.01376 | 0.09977 | — | 1.00000 | Weak evidence |
| T3 | 120 | ETH/USDT | 1h-without-activity | Lagged open logistic | 0.01545 | -0.00313 | 0.00975 | 0.02270 | 2.06992 | 1.00000 | Stress nonpositive / Weak evidence |
| T3 | 120 | ETH/USDT | 6h-without-relative | Lagged open logistic | 0.01152 | -0.11993 | 0.00129 | 0.22726 | 1.04064 | 1.00000 | Stress nonpositive / Weak evidence |
| T3 | 120 | ETH/USDT | 1h-without-volatility | Lagged open logistic | -0.02811 | -0.00141 | -0.01478 | 0.04322 | 0.34961 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | ETH/USDT | 1h-without-relative | Lagged open logistic | -0.05570 | -0.01704 | -0.01995 | 0.08818 | 0.36836 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| T3 | 120 | ETH/USDT | 6h-without-trend | Lagged open logistic | -0.05645 | -0.23631 | -0.00342 | 0.27505 | 0.88412 | 1.00000 | Fee-sensitive loss / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | ETH/USDT | 1h-without-trend | Lagged open logistic | -0.06110 | -0.08251 | -0.01754 | 0.06110 | 0.32838 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| T3 | 120 | ETH/USDT | 24h-without-volatility | Lagged open logistic | -0.06506 | -0.09569 | -0.00642 | 0.20320 | 0.31050 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | ETH/USDT | 1h-full | Lagged open logistic | -0.11042 | -0.07404 | -0.03482 | 0.11304 | 0.22730 | 1.00000 | Negative even adding fees back / Stress nonpositive / Weak evidence |
| T3 | 120 | ETH/USDT | 6h-full | Lagged open logistic | -0.16469 | -0.33863 | -0.01154 | 0.36397 | 0.68607 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| T3 | 120 | ETH/USDT | 6h-without-activity | Lagged open logistic | -0.29996 | -0.46153 | -0.02068 | 0.49016 | 0.33494 | 1.00000 | Negative even adding fees back / Stress nonpositive / No probability gain / Weak evidence |
| V1-1 | 100 | BTC/USDT | interaction | Pooled regime frequency | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| V1-1 | 100 | BTC/USDT | relative | Pooled regime frequency | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / Weak evidence |
| V1-1 | 100 | ETH/USDT | interaction | Pooled regime frequency | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| V1-1 | 100 | ETH/USDT | relative | Pooled regime frequency | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| V1-2 | 100 | BTC/USDT | interaction | Pooled regime frequency | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| V1-2 | 100 | BTC/USDT | relative | Pooled regime frequency | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| V1-2 | 100 | ETH/USDT | interaction | Pooled regime frequency | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
| V1-2 | 100 | ETH/USDT | relative | Pooled regime frequency | 0.00000 | 0.00000 | — | 0.00000 | — | 1.00000 | No fills / Stress nonpositive / No probability gain / Weak evidence |
