# Risk policy

Current execution allowance is zero. Market data and research cannot place any orders. A rank is not an authorization. No borrowing, short sales, leverage, forced return targets or real trading. Asset moves of 3%, 5% or 10% say nothing by themselves about position return, portfolio return or realized net profit.

Paper caps are 5% of equity per asset, 10% total, two positions, 7.5% combined for correlated assets, 1% daily loss, 5% peak drawdown, 2% stop trigger and 30-minute cooldown. Check spread, depth, freshness, uncertainty, costs, duplicate IDs and portfolio state before every order. Reduce size with volatility. Fail closed on outages, anomalous fills, manual halt or unvalidated models. Only reviewed human configuration changes can raise caps.

Require out-of-sample validation after fees, spread, slippage, latency and volume limits. No assumed executable arbitrage. Test tail losses, ruin thresholds, streaks and drawdown with contiguous blocks, sensitivity checks and regime-specific samples before enabling allocation.

## Replay only

apex.risk checks pair, finite state, positive liquidity (10,000 USDT prior bar), spread ≤ 15 bps, monotonic minute timestamps, loss limits, stop and cooldown. It limits entries to 4.9% of equity and participation to 0.1% of volume. Gap veto above 5% at entry. Exposure can drift with prices. Breaches request exits subject to feasible volume and price. No guaranteed liquidation. No cross-asset account or live veto yet.

apex.statistics.block_risk samples overlapping contiguous blocks of daily net returns with replacement. Defaults are seven-day blocks, 2,000 independent simulated paths, 30 days, seed 42, at least 90 days of data, no daily change beyond ±100%. Assumes approximate stationarity and breaks dependence between blocks. Loss probabilities refer to wealth below initial at days 1, 7, 30. Ruin means touching half initial wealth. Drawdown is peak relative. VaR uses the least loss in the worst rounded-up 5% of terminal losses and CVaR their mean. Monte Carlo standard error bound covers probability simulation only. Sampling, regime and model error remain. Validate sensitivity to block length and regime before use. Insufficient real daily history here.

## Phase 4 implementation

apex.guard authorizes every virtual fill. Both assets count toward a conservative correlated maximum of 7.5%, stricter than the 10% total. At most two positions. Target 4.9% before volatility scaling, 7.4% combined and 5% of quoted size. Above 0.3% minute volatility, reduce size inversely. Bid-side marks, ask/bid fills with adverse 5 bps and 10 bps fees. Top depth ≥1,000 USDT per side, spread ≤15 bps, confidence ≥0.65 and uncertainty ≤0.2. No pyramiding. Paper orders use the first fresh snapshot after closed data. Quotes expire at 15 seconds, candles at 90. Stop trigger 2%, cooldown 30 minutes, daily loss latch 1% resetting UTC, persistent 5% drawdown latch. Exits are liquidity limited. Never assume stop prices are achievable. Manual HALT vetoes even exits. Reconcile cost basis before and after both decisions in one SQLite transaction. Approval set empty. Synthetic tests alone temporarily authorize fixtures.

Use intervals for descriptive split-calibrated absolute ridge residuals on B development. Train 90 days, calibrate until day 120, score to day 180. Skip 24 hours at each boundary and sample every six hours. Nominal 90% coverage fell to 89.09% of 55 high-volatility BTC windows and 77.78% of 45 ETH. No guarantee under dependence or drift. reports/intervals.json includes block risk on 179 daily asset returns for 3, 7 and 14-day blocks. These are asset scenarios, not portfolio results.
apex.opportunities.rank excludes unvalidated, uncertain, stale or thin estimates before adjusting net edge for downside, volatility, quality, strategy reliability, regime, correlation and liquidity. There are currently no eligible estimates. The watchlist remains descriptive.

Study D splits virtual funding before sizing each asset. No borrowing across accounts. Unused capital stays in cash. Unresolved exits incur a marking reserve and disqualify follow-up. No allocation policy has deployment rights.

The full-history operational check currently requires all funds held in cash and no orders filled, including after restarts. A rejected proposal may appear in the log. Any eventual change in eligibility requires a separately reviewed version of this audit. Each new row carries an integrity version. The independent risk gate remains unchanged.

## Conditional asset risk

Daily forecasts use prior close-to-close moves with a one-day embargo and 120-observation minimum. Report the worst ceil(5% × n) losses with at least 40 observations per matching trend or volatility group. Ties at the VaR threshold do not count as exceedances. Compare direction Brier error with the unconditional estimate on the same dates. The asset moves exclude trading costs and do not describe the cash portfolio.

Monthly simulations condition only the first block on the observed volatility class with at least 20 historical starts. Later blocks are unconditional and contiguous within each block. Evaluate the simulated probability of a 5% drawdown and of halving wealth against subsequent disjoint observations. Three block sizes reuse each outcome. Path counts do not increase the number of observed outcomes.

K1 funding scales an isolated research account using prior calibration uncertainty, lagged liquidity and covariance-based volatility targeting. Shares are bounded to 80% of capital per account and 100% combined, with the per-trade simulation risk veto applied inside each account. Daily experiments do not carry profits or losses across resets. This is not a paper authorization. No change to paper exposure limits.

M1–Q1 are research-only. O1 and its daily funding experiments use the existing risk-veto replay. No fitted predictor, allocation, variance estimate or ranked row is eligible to issue paper orders. No limit or statistical threshold changed.

Each paper decision records a cutoff and pair ID, terminal status, residual position units and whether a pending order exists. Only authorized nonzero decisions receive immediate-or-cancel semantics. A partial liquidation reduces inventory without queuing another fill. Any subsequent liquidation needs a fresh veto check. Existing historical rows remain unchanged. The independent verifier checks the new fields once they first appear.

## Research allocation diagnostic

For a flat simulated 10,000 USDT account, apex.allocation.diagnostic requires the current research champion, independent estimates, fresh quotes, positive conservative edge after doubled costs and an entry decision from the immutable paper guard. It cannot place orders or change account state. Missing, stale, conflicting or unapproved inputs yield cash or exclude the affected asset. Fee and impact assumptions have floors of 10 and 5 bp per side before doubling. Confidence, regime fit, reliability and quality discount the remaining edge.

The fixed two-asset grid uses 0.1 percentage point increments, up to 4.9% per asset and 7.4% combined. It respects tighter veto, volatility and depth limits. It uses the larger of predicted volatility and downside, absolute correlation, a 0.3% basket risk ceiling and an objective of expected conservative return less 50 times variance. These design choices have been checked with fixtures only. They provide no evidence of an edge. Deployment remains blocked.
