# Limitations

- Linux launch and wheels require native verification. No long-duration soak or fault injection on real hardware.
- Sync checks the full retained range, so latency grows with history. Files have structural checks, no authenticity guarantee. Atomic replacement is per file, not an all-market transaction.
- No historical order book. Sampling and response delays can miss market changes. A network failure suspends that cycle. In-memory rate-limit state resets on process restart.
- Dashboard, trading, model training, automatic model recovery and promotion are pending. Never interpret collected prices as performance.
- Scanner runs serially via one bulk request. No historical universe archive, exchange-listing validation, manipulation detection, calibrated predictive ranking or strategy activation.
- Phase 3 remains open. Development replay is short, single-asset, uses assumed execution costs, and has no independent final evaluation, fitted model, corrected significance tests or deployment eligibility. Block risk has synthetic tests only.
- Protocol A supersedes the short development replay limitation. Hourly execution is still approximate, the passive index ignores size and intrabar liquidity and the comparison covers only two surviving assets.
- The paper foundation exists. No noncash strategy is approved. Loss thresholds request feasible exits, not guaranteed loss limits. Simulated depth cannot establish actual fills.
