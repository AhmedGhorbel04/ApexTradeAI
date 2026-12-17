"""Research triage. A ranked estimate never grants execution authority."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Estimate:
    asset: str
    expected: float
    success: float
    downside: float
    uncertainty: float
    volume: float
    depth: float
    spread_bps: float
    fee_bps: float
    impact_bps: float
    volatility: float
    regime_fit: float
    reliability: float
    correlation: float
    quality: float
    age_ms: int
    independent: bool


@dataclass(frozen=True)
class Scoring:
    min_volume: float = 1000000
    min_depth: float = 1000
    max_age_ms: int = 15000
    minimum_quality: float = 0.95
    uncertainty_weight: float = 1
    correlation_penalty: float = 0.5

    def __post_init__(self):
        if (not all(math.isfinite(x) and x>0 for x in vars(self).values())
                or max(self.correlation_penalty,self.minimum_quality)>1):
            raise ValueError("Invalid ranking settings")


def rank(items, policy=Scoring()):
    result = []
    for x in items:
        probabilities = (x.success, x.regime_fit, x.reliability, x.quality)
        risks = (x.downside, x.uncertainty, x.spread_bps, x.impact_bps, x.fee_bps, x.volatility)
        if (x.independent is not True or not all(0<=p<=1 for p in probabilities)
                or not all(math.isfinite(v) and v>=0 for v in risks)
                or not all(math.isfinite(v) for v in (x.depth,x.volume,x.expected))
                or not -1<=x.correlation<=1 or not 0<=x.age_ms<=policy.max_age_ms
                or x.depth < policy.min_depth or x.volume < policy.min_volume
                or x.quality < policy.minimum_quality or x.success<0.65):
            continue
        costs = (x.spread_bps+2*(x.fee_bps+x.impact_bps))/10000
        conservative = x.expected-costs-policy.uncertainty_weight*x.uncertainty
        if conservative <= 0:
            continue
        size = min(1,math.sqrt(x.depth/(10*policy.min_depth)))
        score = (conservative / max(1e-6,x.downside+x.volatility) * math.prod(probabilities)
                 * size * (1-policy.correlation_penalty*abs(x.correlation)))
        if score>0 and math.isfinite(score):
            result.append(dict(asset=x.asset,score=score,net_estimate=x.expected-costs))
    return sorted(result,key=lambda item:(-item["score"],item["asset"]))


def loop_return(usdt_btc, btc_eth, usdt_eth, size, fee=0.001, impact=0.0005):
    """USDT → BTC → ETH → USDT hypothetical cycle, with each leg size checked.

    Quotes are USDT per BTC, BTC per ETH and USDT per ETH, respectively.
    """
    if not (0<fee<1 and 0<impact<1 and math.isfinite(size) and size>0):
        raise ValueError("Invalid triangle")
    if max(q.observed_ms for q in (usdt_btc,btc_eth,usdt_eth))-min(
            q.observed_ms for q in (usdt_btc,btc_eth,usdt_eth))>1000:
        return None
    btc = size/(usdt_btc.ask*(1+impact))
    eth = btc*(1-fee)/(btc_eth.ask*(1+impact))
    selling = eth*(1-fee)
    if btc>0.05*usdt_btc.ask_qty or eth>0.05*btc_eth.ask_qty or selling>0.05*usdt_eth.bid_qty:
        return None
    return selling*usdt_eth.bid*(1-impact)*(1-fee)/size-1
