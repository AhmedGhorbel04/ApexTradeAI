"""T1. Partition sealed S1 score differences. No estimator or optimizer."""
from collections import defaultdict
from math import fsum, isclose

from .archive import HOUR, MODEL_START, digest
from .market import PAIRS


def attribute(rows):
    n = len(rows)
    partitions = {key:defaultdict(list) for key in ("width","outcome","period")}
    for i,row in enumerate(rows):
        fixed,scaled = row["fixed"],row["scaled"]
        widths = [x["q95"]-x["q05"] for x in (fixed,scaled)]
        if not all(w>0 for w in widths):
            raise ValueError("Collapsed interval")
        ratio = widths[1]/widths[0]
        issued = "narrow" if ratio<0.8 else "wide" if ratio>1.2 else "similar"
        actual = row["change"]
        outcome = "below" if actual<scaled["q05"] else "above" if actual>scaled["q95"] else "inside"
        if scaled["covered"]!=(outcome=="inside"):
            raise ValueError("Inconsistent coverage")
        partitions["width"][issued].append(row)
        partitions["outcome"][outcome].append(row)
        partitions["period"]["early" if i<n//2 else "late"].append(row)

    def report(group):
        result = dict(n=len(group))
        for loss in ("crps","brier"):
            total = fsum(r["fixed"][loss]-r["scaled"][loss] for r in group)
            result[loss] = dict(mean=total/len(group),contribution=total/n)
        for name in ("fixed","scaled"):
            result[name] = dict(coverage=sum(r[name]["covered"] for r in group)/len(group),
                bias=fsum(r[name]["p_clear"]-(r["change"]>0.0034) for r in group)/len(group))
        return result

    return {k:{label:report(v) for label,v in groups.items()} for k,groups in partitions.items()}


def explain(parent):
    results = {}
    for pair in PAIRS:
        rows = parent["series"][pair]["rows"]
        if len(rows)!=319 or any(r["cutoff_ms"]!=MODEL_START+(4321+6*i)*HOUR
                                 for i,r in enumerate(rows)):
            raise ValueError("Unexpected S1 schedule")
        results[pair] = attribute(rows)
        for groups in results[pair].values():
            for metric in ("crps","brier"):
                expected = parent["comparisons"][pair+" "+metric]["reduction"]
                if not isclose(fsum(g[metric]["contribution"] for g in groups.values()),
                               expected,abs_tol=1e-14):
                    raise ValueError("Unreconciled score difference")
    return dict(source=digest(parent),attribution=results,approved=False)
