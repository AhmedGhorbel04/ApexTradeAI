# Experiments

No investment hypothesis validated. Record attempted hypotheses including rejections, dataset fingerprints, training and evaluation intervals, trial budgets, corrected statistics and deployment decisions. See BENCHMARKS.md for engineering runs.

## Baseline v1, 2026-12-17

Dataset SHA-256 6b105e1253f9a5ab66f271c34ae68184edaf236be365bfcef751046451c954f7, exclusive development end 1797512880000 UTC ms. Two pairs × four deterministic benchmarks × two successive windows × two stress levels. Fixed rules with no fitting. Expanding prior intervals of 600 and 900 minutes followed by 21 bars for separation and warmup, then 279 evaluated minutes each. Each trial starts independently at 10,000 virtual USDT. One full minute between signal close and attempted execution. Assumed 10 bps fee per side, 4 bps full spread and 5 bps slippage per side, doubled under stress. Adverse open-price adjustment must fit inside bar extremes and pass a volume cap. No historical order book. Positions marked to final close without hypothetical exit fees. Report counts of 70 BTC and 64 ETH simulated fills across overlapping scenarios are engineering observations only. No return inference, selection or promotion. Reserve later data for independent evaluation.

## Baseline v2

Same fixed rules and development fingerprint. Added unannualized minute Sharpe and Sortino with zero reference return, count and P&L of fully closed round trips, win rate, profit factor, fill frequency and unscaled passive asset price change before costs. Undefined ratios remain null. This price comparison is not an executable trade. The split helper excludes training labels overlapping the boundary. No model fitted. Holm adjustment is unit-tested but unused because no family of valid p-values exists. No incremental strategy trials or promotion.
