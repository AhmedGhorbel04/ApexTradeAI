"""python -m apex [sync|run|stop|status]"""
import argparse
import json
import os
import signal
import time
from dataclasses import asdict
from threading import Event

from .storage import Storage, configure, publish


def cadence(started, finished):
    """Aim for :15 UTC after the next close. Never replay missed requests in a burst."""
    if finished<started:
        return 60
    earliest = (int(started//60)+1)*60+15
    latest = int(finished//60)*60+15
    target = max(earliest, latest)
    if target-finished<3:
        target += 60
    return target-finished


def wait_cycle(stop,done,delay,clock=time.monotonic):
    deadline = clock()+delay
    while not stop.exists():
        remaining = deadline-clock()
        if remaining<=0 or done.wait(min(1,remaining)):
            break


def main():
    configure()
    args = argparse.ArgumentParser(description="ApexTrade public data collector")
    args.add_argument("command", choices=("sync", "run", "stop", "status", "scan", "replay", "verify",
                                          "backfill", "study", "paper", "halt", "resume", "archive-b", "features",
                                          "models", "ensemble", "registry", "learning", "discover", "intervals",
                                          "context", "council", "episodes", "dashboard", "rehearse", "relative",
                                          "backup", "forward", "observe", "stop-observer", "archive-d", "allocation",
                                          "tail-risk","watch-run","watch-observe"),
                      nargs="?", default="sync")
    command = args.parse_args().command
    if command == "dashboard":
        from .dashboard import main as dashboard
        dashboard()
        return 0
    storage = Storage()
    if command in ("watch-run","watch-observe"):
        from .supervisor import main as supervise
        return supervise(storage,command.removeprefix("watch-"))
    stop = storage.data / ("STOP" if command in ("run","stop") else "STOP-JOB")
    snapshot = storage.data / "status.json"
    halt = storage.data / "HALT"
    if command=="observe":
        from .observer import main as observe
        observe()
        return 0
    if command=="stop-observer":
        (storage.data / "STOP-OBSERVER").touch()
        return 0
    if command == "forward":
        from .history import History
        from .forward import review
        history = History(storage)
        try:
            print(json.dumps(review(history)))
        finally:
            history.db.close()
        return 0
    if command == "backup":
        from .recovery import backup
        print(json.dumps(backup(storage)))
        return 0
    if command in ("halt", "resume"):
        if command == "halt":
            halt.touch()
        else:
            halt.unlink(missing_ok=True)
        print(json.dumps({"halted": halt.exists()}))
        return 0
    if command == "stop":
        stop.touch()
        (storage.data/"STOP-JOB").touch()
        return 0
    if command == "status":
        print(json.dumps(dict(storage=storage.measure(), halted=halt.exists(),
                              marker=(storage.data / "running.json").exists(),
                              last_cycle=json.loads(snapshot.read_text()) if snapshot.exists() else None)))
        return 0

    from .history import History
    from .market import PAIRS, Spot
    from .scanner import refresh

    done = Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: done.set())
    if command in ("archive-d","allocation","tail-risk"):
        from .archive import ALLOCATION_START, backfill
        with storage.lock("allocation"):
            history = History(storage)
            try:
                if command=="tail-risk":
                    from .tailrisk import run
                    print(json.dumps(run(history)))
                    return 0
                if command=="allocation":
                    from .allocation import study as compare_allocations
                    print(json.dumps(compare_allocations(history)))
                    return 0
                result = backfill(history, Spot(storage), done.is_set, ALLOCATION_START)
                print(json.dumps(result))
                return int(bool(result.get("interrupted")))
            finally:
                history.db.close()
    with storage.writer(command) as interrupted:
        log = storage.logger()
        if interrupted:
            log.warning("Unclean exit detected, rechecking history")
        if os.environ.get("APEX_SUPERVISED")!="1":
            with storage.lock("watch-run"):
                stop.unlink(missing_ok=True)
        if command == "council":
            from .council import review
            print(json.dumps(review(storage)))
            return 0
        if command == "context":
            from .context import collect
            print(json.dumps(collect(storage, Spot(storage))))
            return 0
        if command == "registry":
            from .registry import import_b
            print(json.dumps(import_b(storage)))
            return 0
        if command not in ("scan", "run", "sync", "paper"):
            from .replay import experiment
            from .verify import verify
            history = History(storage)
            try:
                if command == "relative":
                    from .relative import diagnose
                    print(json.dumps(diagnose(history)))
                elif command == "rehearse":
                    from .soak import rehearsal as run_soak
                    print(json.dumps(run_soak(history)))
                elif command == "episodes":
                    from .agent_lab import experiment as episodes
                    print(json.dumps(episodes(history)))
                elif command == "intervals":
                    from .uncertainty import assess
                    print(json.dumps(assess(history)))
                elif command == "discover":
                    from .discovery import discover
                    print(json.dumps(discover(history, lambda: done.is_set() or stop.exists())))
                elif command == "learning":
                    from .learning import rehearsal
                    print(json.dumps(rehearsal(history)))
                elif command == "ensemble":
                    from .ensemble import evaluate
                    print(json.dumps(evaluate(history)))
                elif command == "models":
                    from .models import validate
                    print(json.dumps(validate(history)))
                elif command == "features":
                    from .features import diagnostics
                    print(json.dumps(diagnostics(history)))
                elif command == "study":
                    from .study import study
                    print(json.dumps(study(history)))
                elif command in ("backfill", "archive-b"):
                    from .archive import MODEL_START, START, backfill
                    origin = MODEL_START if command == "archive-b" else START
                    result = backfill(history, Spot(storage), lambda: done.is_set() or stop.exists(), origin)
                    print(json.dumps(result))
                    return int(bool(result.get("interrupted")))
                elif command == "replay":
                    print(experiment(history))
                else:
                    print(json.dumps(verify(history, Spot(storage))))
            finally:
                history.db.close()
            return 0
        source = Spot(storage)
        if command == "scan":
            print(json.dumps(refresh(storage, source)))
            return 0
        history = History(storage)
        try:
            while not done.is_set() and not stop.exists():
                result = {"started": time.time(), "pairs": {}, "complete": False}
                try:
                    storage.maintain()
                    storage.admit()
                    cutoff = result["cutoff_ms"] = source.cutoff()
                    for pair in PAIRS:
                        if done.is_set() or stop.exists():
                            break
                        count, complete = history.sync(source, pair, cutoff)
                        quote = source.quote(pair)
                        result["pairs"][pair] = dict(inserted=count, complete=complete,
                                                     quote=asdict(quote), spread_bps=quote.spread_bps)
                    result["complete"] = (len(result["pairs"]) == len(PAIRS)
                                          and all(p["complete"] for p in result["pairs"].values())
                                          and time.time() * 1000 - cutoff < 90000)
                except Exception as exc:
                    result["error"] = type(exc).__name__
                    log.error("Cycle suspended %s", result["error"])
                if command in ("run", "paper") and result["complete"] and not done.is_set() and not stop.exists():
                    from .paper import cycle
                    try:
                        from .features import features
                        windows = [history.bars(p, cutoff-49*60000, cutoff) for p in PAIRS]
                        for i,p in enumerate(PAIRS):
                            if len(windows[i]) == 49:
                                _, label, vol = features(windows[i], windows[1-i], 48, 60000)
                                result["pairs"][p].update(regime=label, volatility=vol)
                        result["paper"] = cycle(history, result)
                    except Exception as exc:
                        result["paper_error"] = type(exc).__name__
                        log.error("Paper suspended %s", result["paper_error"])
                if command == "run" and result["complete"] and not done.is_set() and not stop.exists():
                    try:
                        result["scanner"] = refresh(storage, source)
                    except Exception as exc:
                        result["scanner_error"] = type(exc).__name__
                        log.warning("Scanner suspended %s", result["scanner_error"])
                    try:
                        from .learning import scheduled
                        result["learning"] = scheduled(history, result["cutoff_ms"])
                    except Exception as exc:
                        result["learning_error"] = type(exc).__name__
                        log.warning("Learning suspended %s", result["learning_error"])
                    try:
                        from .context import collect
                        result["context"] = collect(storage, source)
                    except Exception as exc:
                        result["context_error"] = type(exc).__name__
                        log.warning("Context unavailable %s", result["context_error"])
                if command == "run":
                    from .soak import record
                    try:
                        result["soak"] = record(storage, result)
                    except Exception as exc:
                        log.error("Health record failed %s", type(exc).__name__)
                        result["health_error"] = type(exc).__name__
                    if "paper" in result and "soak" in result:
                        try:
                            from .recovery import backup
                            from .registry import registry
                            if not (storage.data / "research.sqlite").exists():
                                with registry(storage):
                                    pass
                            day = int(time.time()) // 86400
                            receipt = storage.root / "checkpoints/safety" / f"utc-{day}" / "receipt.json"
                            if not receipt.exists():
                                backup(storage)
                        except Exception as exc:
                            result["backup_error"] = type(exc).__name__
                            log.error("Backup failed %s", result["backup_error"])
                result["storage"] = storage.measure()
                payload = json.dumps(result, allow_nan=False)
                publish(snapshot, payload.encode())
                print(payload, flush=True)
                log.info("Complete=%s", result["complete"])
                if command in ("sync", "paper"):
                    return 0 if result["complete"] and (command == "sync" or "paper" in result) else 1
                wait_cycle(stop,done,cadence(result["started"],time.time()))
        finally:
            history.db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
