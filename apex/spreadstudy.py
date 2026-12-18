"""P1. Residual persistence under a paired random-walk null. No trade construction."""
import math
import numpy as np

from .archive import MODEL_START, digest, read
from .market import PAIRS


def residual(x,y):
    dx = x-x.mean(axis=-1,keepdims=True)
    dy = y-y.mean(axis=-1,keepdims=True)
    denom = np.sum(dx*dx,axis=-1,keepdims=True)
    if np.any(denom<1e-12):
        raise ValueError("Constant explanatory price")
    slope = np.sum(dx*dy,axis=-1,keepdims=True)/denom
    return dy-slope*dx,slope


def statistic(errors):
    lag = errors[...,:-1]
    diff = np.diff(errors,axis=-1)
    ss = np.sum(lag*lag,axis=-1)
    if np.any(ss<=1e-12):
        raise ValueError("Degenerate residual")
    beta = np.sum(diff*lag,axis=-1)/ss
    variance = np.sum((diff-beta[...,None]*lag)**2,axis=-1)/(lag.shape[-1]-1)
    if np.any(variance<=1e-20):
        raise ValueError("No residual variation")
    return beta*np.sqrt(ss/variance)


def cointegration(logs,split):
    if logs.shape[0]!=2 or not 120<=split<len(logs[0])-12 or not np.isfinite(logs).all():
        raise ValueError("Invalid fit window")
    x,y = logs[:,:split]
    fit,slope = residual(x,y)
    observed = float(statistic(fit))
    rng = np.random.default_rng(42)
    steps = np.diff(logs[:,:split],axis=1)
    steps -= steps.mean(axis=1,keepdims=True)
    count = 0
    for start in range(0,499,16):
        indices = rng.integers(0,split-1,(min(16,499-start),split-1))
        paths = np.pad(steps[:,indices].cumsum(axis=2),((0,0),(0,0),(1,0)))
        simulated,_ = residual(*paths)
        count += int((statistic(simulated)<=observed).sum())
    beta = float(slope[0])
    spread = logs[1,split:]-beta*logs[0,split:]-(y.mean()-beta*x.mean())
    sd = float(fit.std(ddof=1))
    changes = [abs(spread[i])-abs(spread[i+6]) for i in range(0,len(spread)-6,6)
               if abs(spread[i])>=2*sd]
    return dict(beta=beta,statistic=observed,p=(count+1)/500,fit_sd=sd,
                subsequent_shift=float(spread.mean()/sd),events=len(changes),
                narrower=int(sum(v>0 for v in changes)),above_68bp=int(sum(v>0.0068 for v in changes)))


def variance_scores(closes,split,volume=None):
    if split<25 or (volume is not None and len(volume)!=len(closes)):
        raise ValueError("Invalid variance inputs")
    by_regime = {}
    changes = np.diff(np.log(closes))
    ew = changes[0]**2
    tests = []
    for i,r in enumerate(changes):
        ew = 0.94*ew+0.06*r*r
        # Return i ends at close i+1. Future returns start at i+1.
        if i+1<split or (i+1-split)%6 or i+6>=len(changes):
            continue
        target = float(np.sum(changes[i+1:i+7]**2))
        forecasts = [float(np.sum(changes[i-23:i+1]**2)/4),float(6*ew)]
        if target<=0 or min(forecasts)<=0:
            raise ValueError("Degenerate variance")
        tests.append([target/f-math.log(target/f)-1 for f in forecasts])
        if volume is not None:
            end = i+2
            slope = "up" if closes[end-1]>closes[end-25] else "down"
            high = volume[end-1]>np.median(volume[end-25:end-1])
            by_regime.setdefault(slope+("-high" if high else "-low"),[]).append(tests[-1])
    if not tests:
        raise ValueError("No scores")
    q = np.asarray(tests)
    strata = {k:dict(n=len(v),loss=np.mean(v,axis=0).tolist()) for k,v in by_regime.items()}
    return dict(n=len(q),rolling=float(q[:,0].mean()),ewma=float(q[:,1].mean()),strata=strata,
                ewma_wins=int((q[:,1]<q[:,0]).sum()))


def run(h):
    rows = [read(h,p,0,260,MODEL_START) for p in PAIRS]
    closes = np.array([[r[4] for r in series] for series in rows])
    split = 180*24
    return dict(source=digest(rows),spread=cointegration(np.log(closes),split),
                variance={p:variance_scores(c,split,[r[5] for r in v])
                          for p,c,v in zip(PAIRS,closes,rows,strict=True)},
                approved=False)
