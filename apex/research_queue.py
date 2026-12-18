"""A bounded offline queue. Only locally registered functions, never commands from disk."""
import os
import time
from contextlib import closing

from .forecast import read,save
from .history import History
from .rotation import BEGIN,WEEK,HOUR
from .storage import Storage,configure

# Relative research value and initial CPU budget estimate in seconds.
PLAN = {"M1":(10,3),"N1":(10,12),"O1":(8,10),"P1":(6,2),"Q1":(4,1)}
BLOCKS = {f"M2-{i+1}":BEGIN+(i+1)*WEEK+HOUR for i in range(8)}
KEYS = (*PLAN,*BLOCKS)


def order(now,completed,failed):
    ready = {k:(9,6) for k,t in BLOCKS.items() if t<=now}
    ready.update(PLAN)
    for name in ("N1","O1"):
        if ("M1" if name=="N1" else "N1") not in completed:
            ready.pop(name)
    return sorted((k for k in ready if k not in completed and failed.get(k,0)<2),
                  key=lambda k:-ready[k][0]/ready[k][1])


def compute(history,key,now):
    if key=="M1":
        from .postmortem import build
        return dict(rows=build(history),approved=False)
    if key=="N1":
        from .causes import run
    elif key=="P1":
        from .spreadstudy import run
    elif key=="O1":
        from .horizons import run
    elif key=="Q1":
        from .rotation import pilot as run
    elif key in BLOCKS:
        from .rotation import weekly
        return weekly(history,list(BLOCKS).index(key),now)
    else:
        raise ValueError("Unregistered experiment")
    return run(history)


def available():
    if os.name=="nt":
        import ctypes
        values = (ctypes.c_ulonglong*8)()
        values[0] = ctypes.sizeof(values)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(values)):
            return 0
        return values[2]
    return os.sysconf("SC_AVPHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")


def folder(store):
    root = store.root/"reports"/"quant"
    if root.resolve()!=root:
        raise ValueError("Linked research directory")
    return root


def load(root,key):
    if key not in KEYS:
        raise ValueError("Invalid experiment")
    path = root/(key+".json")
    if path.is_symlink():
        raise ValueError("Linked result")
    if not path.exists():
        return None
    data = read(path)
    if data["key"]!=key or data["result"]["approved"] is not False:
        raise ValueError("Invalid research receipt")
    return data


def leaderboard(store):
    rows = []
    for key in ("M1","O1"):
        receipt = load(folder(store),key)
        if receipt:
            result = receipt["result"]
            rows.extend(result["rows"] if key=="M1" else [r["row"] for r in result["trials"]])
    return sorted(rows,key=lambda r:(r["study"],r["fold"],r["pair"],-r["net"]))


def tick(store,now):
    if any((store.data/k).exists() for k in ("HALT","PAUSE-SERVICE","PAUSE-RESEARCH")):
        return "paused"
    if available() < 1024**3:
        return "low memory"
    store.admit()
    with store.lock("allocation"):
        root = folder(store)
        root.mkdir(parents=True,exist_ok=True)
        path = root/"state.json"
        for item in [path,*(root/(k+".json") for k in KEYS)]:
            if item.is_symlink() or item.with_suffix(".json.part").is_symlink():
                raise ValueError("Linked queue state")
        state = read(path) if path.exists() else dict(attempts={},errors={},completed=[])
        completed = []
        for key in KEYS:
            receipt = load(root,key)
            if receipt:
                if key=="O1" and key not in state["completed"]:
                    from .horizons import index
                    index(store,receipt["result"])
                completed.append(key)
                state["errors"].pop(key,None)
            elif key in state["completed"]:
                raise ValueError("Missing completed experiment")
        state.update(completed=completed,checked=now,running=None)
        ready = order(now,completed,state["attempts"])
        if not ready:
            save(path,state)
            return "review" if state["errors"] else "waiting"
        key = ready[0]
        state["attempts"][key] = state["attempts"].get(key,0)+1
        state.update(running=key)
        state["errors"][key] = "Interrupted"
        save(path,state)
        start,cpu = time.perf_counter(),time.process_time()
        try:
            history = History(store)
            with closing(history.db):
                history.db.execute("SET threads=1")
                result = compute(history,key,now)
            if result["approved"] is not False:
                raise ValueError("Not research")
            store.admit()
            save(root/(key+".json"),dict(key=key,started=now,seconds=time.perf_counter()-start,
                cpu=time.process_time()-cpu,result=result))
            if key=="O1":
                from .horizons import index
                index(store,result)
            completed.append(key)
            del state["errors"][key]
        except Exception as error:
            state["errors"][key] = type(error).__name__
            raise
        finally:
            state.update(running=None)
            save(path,state)
        return key


def main():
    configure()
    return tick(Storage(),time.time_ns()//1_000_000)


if __name__=="__main__":
    print(main())
