"""M1. Read frozen performance, replay only discovery development to recover trade statistics."""
import json
import math
import statistics

from .archive import MODEL_START, digest, read
from .discovery import BUDGET, hypotheses, rule
from .features import features
from .forecast import read as receipt
from .market import PAIRS
from .replay import simulate
from .study import metrics

ARCH = {"cash":"Cash","hold":"Risk-capped hold","sma":"20-hour SMA","momentum":"10-hour momentum",
        "logistic":"Logistic + ridge","forest":"Random forest","equal":"Equal blend",
        "adaptive":"Regime-weighted blend","full":"Logistic, 15 features","compact":"Compact logistic",
        "extra":"Extra trees","blend":"Probability blend","hist":"Histogram boosting",
        "gru":"GRU, 8 units","lstm":"LSTM, 8 units","compression":"Volatility breakout",
        "pullback":"Trend pullback","dislocation":"Log spread reversal","search":"Evolved threshold"}


def frozen(store,letter):
    name = f"study-{letter}.json"
    report = json.loads((store.root/"reports"/name).read_text())
    meta = json.loads((store.data/name).read_text())
    if digest(report)!=meta["report"]:
        raise ValueError("Frozen study mismatch")
    return report,meta


def describe(study,fold,pair,name,arch,base,stress,p,reference=None,loss=None):
    net = base["net"]
    reasons = []
    if name=="cash":
        reasons.append("Approved reserve")
    else:
        if not base["fills"]:
            reasons.append("No fills")
        elif net<=0:
            if net+base["fees"]/10000<=0:
                reasons.append("Negative even adding fees back")
            else:
                reasons.append("Fee-sensitive loss")
        if stress["net"]<=0:
            reasons.append("Stress nonpositive")
        if reference is not None and loss is not None and loss>=reference:
            reasons.append("No probability gain")
        if p is not None and p>0.05:
            reasons.append("Weak evidence")
        if base["drawdown"]>0.05:
            reasons.append("Drawdown cap")
        if base.get("exit_reserve",0)>0:
            reasons.append("Open exit")
        if not reasons:
            reasons.append("Development only")
    return dict(study=study,fold=fold,pair=pair,strategy=name,architecture=arch,
                net=net,stress=stress["net"],sharpe=base["sharpe_hour"],drawdown=base["drawdown"],
                factor=base["profit_factor"],p=p,reason=" / ".join(reasons),fills=base["fills"],
                fees=base["fees"],turnover=base["turnover"],trades=base["completed_trades"],
                brier=loss,reference=reference,approved=name=="cash")


def grid(h):
    saved = json.loads((h.storage.root/"reports/discovery-v1/summary.json").read_text())
    data = [read(h,p,0,180,MODEL_START) for p in PAIRS]
    key = digest(data)
    items = {r["id"]:r for r in saved["results"]}
    if len(items)!=BUDGET or len(saved["results"])!=BUDGET or key!=saved["summary"]["dataset"]:
        raise ValueError("Incomplete discovery evidence")
    for i,pair in enumerate(PAIRS):
        rows,peer = data[i],data[1-i]
        first,end = 121*24,len(rows)
        obs = {j:features(rows,peer,j) for j in range(first-2,end-2)}
        for params in hypotheses():
            old = items.pop(digest([key,pair,params,"v1"]))
            targets = {j:rule(params,v) for j,v in obs.items()}
            stats = []
            for cost,label in enumerate(("validation","stress"),1):
                sim = simulate(pair,rows,"research",first,end,cost,targets=targets)
                out,_ = metrics(sim,rows,first,end,cost)
                if any(out[k]!=old[label][k] for k in ("net","drawdown","fills")):
                    raise ValueError("Discovery replication conflict")
                stats.append(out)
            name,vol,relative = params
            desc = f"Volume ≥ {vol}×"+(" + relative" if relative else "")
            yield dict(describe("Grid","validation",pair,name,desc,*stats,old["adjusted"]),
                       train_net=old["train"]["net"])


def build(h):
    store = h.storage
    reports = store.root/"reports"
    a,_ = frozen(store,"A")
    b,_ = frozen(store,"B")
    d,meta = frozen(store,"D")
    result = []
    for row in a["folds"]:
        if not row["final"] or row["stress"]!=1:
            continue
        name,p = row["strategy"],row["pair"]
        stress, = [r for r in a["folds"] if r["final"] and r["stress"]==2 and
                   r["pair"]==p and r["strategy"]==name]
        result.append(describe("A","final",p,name,ARCH[name],row,stress,row.get("adjusted_p")))
    for fold in b:
        for name,s in fold["candidates"].items():
            case = describe("B","final" if fold["training_days"]==300 else str(fold["training_days"]),
                            fold["pair"],name,ARCH[name],s["base"],s["stress"],s.get("adjusted_p"),
                            fold["baseline"]["brier"],s["brier"])
            if case["net"]<=max(fold["controls"].values()):
                case["reason"] += " / Below control"
            result.append(dict(case,ece=s["ece"],regimes=s["regime_brier"]))
    for name,days in d["outcomes"].items():
        vals = [v["base"]["net"] for v in days]
        comp = meta["comparison"][name]
        if len(vals)!=90 or not math.isclose(statistics.mean(vals),comp["mean"],abs_tol=1e-12):
            raise ValueError("Invalid allocation result")
        stop = comp["unresolved"]
        result.append(dict(study="D",fold="final daily",pair="BTC + ETH",strategy=name,
            architecture="Daily funding",net=comp["mean"],stress=comp["stress"],approved=False,
            sharpe=statistics.mean(vals)/statistics.stdev(vals) if statistics.stdev(vals) else None,
            drawdown=None,factor=None,p=comp.get("cash_adjusted_p"),
            reason=f"{stop} unresolved legs across costs / "+
                   ("Control" if name=="equal" else "Weak evidence versus controls")))
    result.extend(grid(h))
    e = json.loads((reports/"E1/report.json").read_text())
    if digest(e)!=json.loads((reports/"E1/receipt.json").read_text())["digest"]:
        raise ValueError("E1 digest conflict")
    for study,doc in (("E1",e),("I1",receipt(reports/"I1/report.json"))):
        for fold in doc["folds"]:
            for name,run in fold.get("runs",fold["models"]).items():
                m = fold["models"].get(name,{})
                result.append(describe(study,str(fold["day"]),fold["pair"],name,ARCH[name],
                    run["base"],run["stress"],run.get("adjusted"),
                    fold.get("prevalence_brier",fold.get("prevalence")),m.get("brier")))
    for fold in receipt(reports/"K1/report.json")["folds"]:
        for pair,s in fold["tests"].items():
            case = describe("K1",str(fold["day"]),pair,"search",ARCH["search"],
                            s["base"],s["stress"],s["adjusted"])
            if not s["search"]["selected"]:
                case["reason"] = "Abstained after training"
            result.append(case)
    episode = json.loads((reports/"episodes-v1.json").read_text())
    for pair,row in episode["results"].items():
        result.append(dict(study="RL",fold="validation",pair=pair,strategy="agent",
            architecture="Monte Carlo bandit",net=row["agent"],stress=row["stressed"],
            sharpe=None,drawdown=None,factor=None,p=None,approved=False,
            reason="No improvement over cash"))
    if len(result)!=152:
        raise ValueError(f"Unexpected study count {len(result)}")
    return sorted(result,key=lambda r:(r["study"],r["fold"],r["pair"],-r["net"]))


def markdown(rows):
    out = ["# Research leaderboard","",
        "Simulated spot research. Ordered by net result within each study, window and market. "
        "Only the cash reserve is approved. Positive rows remain experimental. "
        "See [failure analysis](FAILURE_ANALYSIS.md) for diagnostics, validation limits and untraded models.","",
        "A and B final rows use published holdout summaries. Other numeric folds show training boundary days "
        "for walk-forward validation. Grid and RL use development validation. D reports average isolated "
        "daily return and RL average episode return. Do not compound or compare unlike intervals. "
        "O1 horizon weights use a separate pre-test calibration window. "
        "T2 and T3 share one correction across 120 comparisons. T3 uses earlier, disjoint history. "
        "Its 120-day boundary refers to training on that archive.","",
        "Returns and drawdowns are percentages. Sharpe is per hourly observation, or per D episode. "
        "Profit factor uses closed trades only. A dash marks missing or undefined metrics. "
        "Holm p refers to within-family one-sided evidence against cash. "
        "Stress doubles modeled costs. B also changes the forecast hurdle.","",
        "| Study | OOS window | Market | Strategy | Architecture | Net % | Stress % | Sharpe | Max DD % | Profit factor | Holm p | Decision evidence |",
        "|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in rows:
        cols = [r[k] for k in ("study","fold","pair","strategy","architecture")]
        for k in ("net","stress","sharpe","drawdown","factor","p"):
            value = r[k]
            cols.append("—" if value is None else f"{value*(100 if k in ('net','stress','drawdown') else 1):.5f}")
        out.append("| "+" | ".join(cols+[r["reason"]])+" |")
    return "\n".join(out)+"\n"
