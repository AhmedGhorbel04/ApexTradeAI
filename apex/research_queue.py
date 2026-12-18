"""A bounded offline queue. Only locally registered functions, never commands from disk."""
import os
import time
from contextlib import closing

from .forecast import read,save
from .breadth import WEEKS
from .history import History
from .rotation import BEGIN,BOOK_BEGIN,BOOK_WEEKS,WEEK,HOUR,DAY
from .storage import Storage,configure
from .weekly import due as weekly_due

# Relative research value and initial CPU budget estimate in seconds.
PLAN = {"M1":(10,3),"N1":(10,12),"O1":(8,10),"P1":(6,2),"Q1":(4,1),"S1":(5,3)}
PLAN.update(T1=(6,1),U1=(4,4),T2=(8,45),T3=(9,20))
BLOCKS = {f"M2-{i+1}":BEGIN+(i+1)*WEEK+HOUR for i in range(8)}
BOOKS = {f"Q2-{i+1}":BOOK_BEGIN+(i+1)*WEEK+HOUR for i in range(BOOK_WEEKS)}
BREADTH = {f"U2-{i+1}":BEGIN+(i+1)*WEEK+HOUR for i in range(WEEKS)}
PLAN.update({"V1-1":(7,30),"V1-2":(7,30)})
TRANSFER = {f"V2-{i+1}":BEGIN+(i+1)*180*DAY+HOUR for i in range(4)}
V_KEYS = ("V1-1","V1-2",*TRANSFER)
DUE = BOOKS|BLOCKS|BREADTH|TRANSFER
KEYS = (*PLAN,*DUE)


def order(now,completed,failed):
    ready = {k:(9,6) for k,t in (DUE|weekly_due(now)).items() if t<=now}
    ready.update(PLAN)
    for name,parent in (("N1","M1"),("O1","N1"),("S1","P1"),("T1","S1"),
                        ("T2","T1"),("T3","T2"),("V1-1","T3"),
                        *zip(V_KEYS[1:],V_KEYS)):
        if parent not in completed:
            ready.pop(name,None)
    return sorted((k for k in ready if k not in completed and failed.get(k,0)<2),
                  key=lambda k:-ready[k][0]/ready[k][1])


def compute(history,key,now):
    if key.startswith("W-"):
        from .weekly import run
        return run(history,key,now)
    if key in V_KEYS:
        # Load both halves of the transaction before spending a trial budget.
        from .transfer import run, review
        if not callable(review):
            raise ValueError("Unavailable registration")
        parents = [load(folder(history.storage),k)["result"] for k in V_KEYS[:V_KEYS.index(key)]]
        return run(history,key,now,parents)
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
    elif key=="T1":
        from .attribution import explain
        return explain(load(folder(history.storage),"S1")["result"])
    elif key in ("T2","T3"):
        from .challengers import run
        parent = load(folder(history.storage),"T2") if key=="T3" else None
        return run(history,key,parent["result"] if parent else None)
    elif key=="U1" or key in BREADTH:
        from .breadth import run
        return run(history,None if key=="U1" else list(BREADTH).index(key),now)
    elif key=="S1":
        from .distributions import run
        parent = load(folder(history.storage),"P1")
        if not parent:
            raise ValueError("Missing P1 receipt")
        return run(history,parent["result"])
    elif key in BOOKS:
        from .rotation import book_week
        return book_week(history,list(BOOKS).index(key),now)
    elif key in BLOCKS:
        from .rotation import weekly
        return weekly(history,list(BLOCKS).index(key),now)
    else:
        raise ValueError("Unregistered experiment")
    return run(history)


def register(store,key,result):
    if key.startswith("W-"):
        from .weekly import register as weekly_register
        return weekly_register(store,key,result)
    if key in V_KEYS:
        from .transfer import review
        parents = [load(folder(store),k)["result"] for k in V_KEYS[:V_KEYS.index(key)]]
        return review(store,[*parents,result])
    if key=="O1":
        from .horizons import index
    elif key=="S1":
        from .distributions import index
    else:
        return
    index(store,result)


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
    if key not in KEYS and not (key.startswith("W-") and key[2:].isascii()
            and key[2:].isdigit() and 1<=len(key[2:])<=5 and not key[2:].startswith("0")):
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
    latest = load(folder(store),"T3") or load(folder(store),"T2")
    if latest:
        rows.extend(latest["result"]["rows"])
    for key in reversed(V_KEYS):
        receipt = load(folder(store),key)
        if receipt:
            rows.extend(receipt["result"]["rows"])
            break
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
        deadlines = DUE|weekly_due(now)
        keys = (*PLAN,*deadlines)
        for item in [path,*(root/(k+".json") for k in keys)]:
            if item.is_symlink() or item.with_suffix(".json.part").is_symlink():
                raise ValueError("Linked queue state")
        state = read(path) if path.exists() else dict(attempts={},errors={},completed=[])
        completed = []
        if set(state["completed"])-set(keys):
            raise ValueError("Unrecognized or future completion")
        for key in keys:
            receipt = load(root,key)
            if receipt:
                if key not in state["completed"]:
                    register(store,key,receipt["result"])
                completed.append(key)
                state["errors"].pop(key,None)
            elif key in state["completed"]:
                raise ValueError("Missing completed experiment")
        state.update(completed=completed,checked=now,running=None)
        from .watchdog import read as local
        live = local(store.data/"status.json",{})
        cutoff = live.get("cutoff_ms")
        clock_ok = (live.get("complete") is True and type(cutoff) is int
                    and cutoff>0 and cutoff%60000==0 and 0<=now-cutoff<=150000)
        if clock_ok and (store.data/"research.sqlite").is_file():
            from .registry import expire,registry
            with registry(store) as db:
                retired = expire(db,cutoff//DAY)
                if retired:
                    state["last_retirement"] = dict(at=now,models=retired)
        ready = order(now,completed,state["attempts"])
        state["ready"] = ready
        state["next_due"] = min((t for k,t in deadlines.items() if k not in completed and t>now),
                                default=None)
        if not ready:
            save(path,state)
            return "review" if state["errors"] else "waiting"
        key = ready[0]
        if key in deadlines:
            # Local time can jump on reboot. Require a recent exchange-checked close.
            due = deadlines[key]
            if not clock_ok or cutoff<due:
                save(path,state)
                return "awaiting_clock"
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
            register(store,key,result)
            completed.append(key)
            state["ready"] = order(now,completed,state["attempts"])
            del state["errors"][key]
        except Exception as error:
            state["errors"][key] = type(error).__name__
            raise
        finally:
            state.update(running=None)
            save(path,state)
        return key


def main(*,automatic=False):
    configure()
    from .continuity import scheduled
    store = Storage()
    if automatic:
        return scheduled(store,tick)
    return tick(store,time.time_ns()//1_000_000)


if __name__=="__main__":
    print(main())
