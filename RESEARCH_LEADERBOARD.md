# Research leaderboard

Simulated spot research. Ordered by net result within each study, window and market. Only the cash reserve is approved. Positive rows remain experimental. See [failure analysis](FAILURE_ANALYSIS.md) for diagnostics, validation limits and untraded models.

A and B final rows use published holdout summaries. Other numeric folds show training boundary days for walk-forward validation. Grid and RL use development validation. D reports average isolated daily return and RL average episode return. Do not compound or compare unlike intervals. O1 horizon weights use a separate pre-test calibration window.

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
