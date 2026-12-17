"""Offline risk estimates for consecutive daily net equity returns."""
import math
import random


def block_risk(daily, *, seed=42, block=7, paths=2000, horizon=30, ruin=0.5):
    if (not 30 <= horizon <= 365 or not 200 <= paths <= 10000 or not 0 < ruin < 1
            or not 1 <= block <= 30 or len(daily) < max(90, 10 * block)
            or not all(math.isfinite(x) and -1 <= x <= 1 for x in daily)):
        raise ValueError("Insufficient data or invalid simulation limits")
    randomizer = random.Random(seed)
    losses = []
    streaks = []
    worst = []
    counts = {1: 0, 7: 0, 30: 0}
    ruined = 0
    for _ in range(paths):
        wealth = peak = floor = 1.0
        drawdown = 0.0
        run = longest = 0
        for step in range(horizon):
            if step % block == 0:
                start = randomizer.randrange(len(daily) - block + 1)
            change = daily[start + step % block]
            wealth *= 1 + change
            peak = max(peak, wealth)
            floor = min(floor, wealth)
            drawdown = max(drawdown, 1 - wealth / peak)
            run = run + 1 if change < 0 else 0
            longest = max(longest, run)
            if step + 1 in counts:
                counts[step + 1] += wealth < 1
        losses.append(1 - wealth)
        worst.append(drawdown)
        streaks.append(longest)
        ruined += floor <= ruin
    tail_size = math.ceil(paths / 20)
    tail = sorted(losses)[-tail_size:]
    return dict(seed=seed, block=block, paths=paths, horizon=horizon, observations=len(daily),
                loss_probability={days: count / paths for days, count in counts.items()},
                var95=tail[0], cvar95=sum(tail)/tail_size, ruin_floor=ruin,
                ruin_probability=ruined/paths, drawdown_over_5pct=sum(x >= 0.05 for x in worst)/paths,
                drawdown95=sorted(worst)[-tail_size], longest_loss_run95=sorted(streaks)[-tail_size],
                max_mc_standard_error=0.5 / math.sqrt(paths))
