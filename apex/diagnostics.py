"""Read-only research comparisons and operational receipts for the local desk."""
import json
import math
import sqlite3
from collections import defaultdict
from contextlib import closing

from .market import PAIRS


def leaderboard(storage):
    path = storage.data / "research.sqlite"
    if not path.is_file():
        return {}
    groups = defaultdict(list)
    candidates = []
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=0.25)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        rows = db.execute("""SELECT id,status,evidence FROM models
                             WHERE length(evidence)<=65536 ORDER BY id LIMIT 100""")
        for name,status,raw in rows:
            evidence = json.loads(raw)
            candidates.append(dict(name=name,status=status,stress=evidence.get("stress_net"),
                                   gain=evidence.get("brier_gain"),excess=evidence.get("excess")))
            for pair,zones in evidence.get("zones",{}).items():
                if pair not in PAIRS:
                    raise ValueError("Unknown market")
                for zone,loss in zones.items():
                    if type(loss) not in (float,int) or not 0<=loss<=1:
                        raise ValueError("Invalid probability score")
                    # Separate studies with different timestamps or validation targets.
                    groups[evidence["source"],pair,zone].append((loss,name))
    return dict(models=candidates,groups=[dict(study=source[:8],pair=pair,regime=zone,
                                                scores=sorted(values))
                                          for (source,pair,zone),values in sorted(groups.items())])


def evidence(storage,now,load,running):
    """Optional files may be absent or damaged without hiding the HALT controls."""
    info = dict(verified=False,observer="Unavailable",errors=[],research_alerts=[])
    try:
        health = load(storage.data/"worker-health.json")
        if health:
            age = now-health["time"]
            roles = {r:health[r]["status"] for r in ("run","observe")}
            info["watchdog"] = dict(age=age,**roles)
            if not 0<=age<90 or any(v!="healthy" for v in roles.values()):
                info["errors"].append("Check watchdog or worker status")
            if health.get("journal_error"):
                info["errors"].append("Incident log unavailable")
        elif running:
            info["errors"].append("Watchdog evidence missing")
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        info["errors"].append("Watchdog evidence unreadable")
    try:
        from .continuity import status
        if (storage.data/"research-health.json").exists():
            info["scheduler"] = status(storage,now)
            task = info["scheduler"]
            info["research_alerts"].extend("Last scheduled check · "+k for k in task.get("worker_alerts",[]))
            if not (task["healthy"] or task["status"]=="running" and 0<=task["age"]<=300):
                info["research_alerts"].append("Check scheduled research heartbeat")
        else:
            info["research_alerts"].append("Scheduled research heartbeat missing")
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        info["research_alerts"].append("Research heartbeat unreadable")
    try:
        from .research_queue import folder,leaderboard as results,load as study,read
        state = folder(storage)/"state.json"
        if state.is_file():
            if state.is_symlink():
                raise ValueError("Linked research state")
            queue = read(state)
            age = now-queue["checked"]/1000
            if not 0<=age<=1800:
                info["research_alerts"].append("Research scheduler stale")
            if queue["errors"] and not queue["running"]:
                info["research_alerts"].append("Check research queue")
            weekly = None
            last = next((key for key in reversed(queue["completed"]) if key.startswith("W-")),None)
            if last:
                item = study(state.parent,last)
                if not item:
                    raise ValueError("Missing weekly receipt")
                r = item["result"]
                weekly = dict(key=last,training=r["training_hours"],test=r["test_hours"],
                              reason=r["insufficient"],board=r["board"])
            info["quant"] = dict(checked=queue["checked"],running=queue["running"],weekly=weekly,
                                 ready=queue.get("ready",[]),next_due=queue.get("next_due"),
                                 completed=len(queue["completed"]),rows=results(storage))
    except (OSError,TypeError,KeyError,ValueError,AttributeError,OverflowError):
        info["research_alerts"].append("Research queue unreadable")
    try:
        from .intelligence import latest as public_data
        info["public"] = public_data(storage,int(now*1000))
        failure = load(storage.data/"public-context-error.json")
        if failure.get("slot")==int(now//3600):
            info["research_alerts"].append("Public context worker unavailable")
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        info["research_alerts"].append("Public context unreadable")
    try:
        info["board"] = leaderboard(storage)
        info["allocation"] = load(storage.data/"study-D.json").get("comparison",{})
    except (OSError,sqlite3.Error,ValueError,TypeError,KeyError,AttributeError):
        info["errors"].append("Research records unavailable")
    try:
        marker = load(storage.data/"observer.json")
        latest = load(storage.root/"reports/operations/latest.json")
        if not marker or not latest:
            return info
        elapsed = now-latest["observed"]
        if (not math.isfinite(elapsed) or not 0<=elapsed<=360
                or not 0<=now-marker["time"]<=360 or latest["observed"]-marker["time"] not in (0,1)):
            info["observer"] = "Stale or inconsistent"
            return info
        info["errors"].extend(sorted(set(latest["errors"])|set(marker["errors"])))
        info["research_alerts"].extend(key for key in ("trend_error","forecast_error","pulse_error","shift_error") if key in latest)
        shifts = latest.get("shifts",{})
        if shifts.get("status")=="measured" and 0<=now*1000-shifts["end"]<=750000:
            info["shifts"] = shifts
        pulse = latest.get("pulse",{})
        if pulse.get("status")=="sampled" and 0<=now*1000-pulse["observed"]<=420000:
            info["pulse"] = pulse
        trends = (latest.get("trends") or {}).get("latest")
        if trends and 0<=now*1000-trends["observed_ms"]<=360000:
            info["trends"] = trends
        forecast = latest.get("forecast") or {}
        info["competition"] = forecast.get("competition",{})
        info["scored"] = forecast.get("recent_scored",0)
        item = forecast.get("latest")
        if item and item["research_only"] is True and item["observed"]<=now*1000<item["end"]:
            info["forecast"] = item
        info.update(uptime=latest.get("uptime"),observed=latest["observed"],cycles=latest.get("checks",{}).get("paper_cycles"),
                    backup=bool(latest.get("backup")),study_c=latest.get("study_c"),
                    observer="Check alerts" if info["errors"] else "Current")
        info["verified"] = bool(running and not info["errors"] and info["cycles"] and info["backup"]
                                and latest["verified_window"] is True and latest["uptime"]["passed"] is True)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        info["errors"].append("Observer records unavailable")
    return info
