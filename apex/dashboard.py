"""Local monitor. Read-only data views and a narrow same-origin control API."""
import ctypes
import json
import os
import secrets
import sqlite3
import statistics
import subprocess
import sys
import time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .diagnostics import evidence
from .market import MINUTE, PAIRS
from .storage import Storage, configure

HOST = "127.0.0.1"


def load(path):
    if not path.exists():
        return {}
    if path.stat().st_size > 2_000_000:
        raise ValueError("Oversized snapshot")
    return json.loads(path.read_text())


def resources():
    if os.name == "nt":
        k = ctypes.windll.kernel32
        idle, kernel, user = (ctypes.c_uint64() for _ in range(3))
        memory = (ctypes.c_uint64*8)()
        memory[0] = 64
        if not (k.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user))
                and k.GlobalMemoryStatusEx(memory)):
            raise OSError("Resource metrics unavailable")
        return idle.value,kernel.value+user.value,1-memory[2]/memory[1]
    cpu = list(map(int,Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    mem = {r.split()[0]:int(r.split()[1]) for r in Path("/proc/meminfo").read_text().splitlines()}
    return cpu[3]+cpu[4],sum(cpu),1-mem["MemAvailable:"]/mem["MemTotal:"]


def ledger(storage):
    path = storage.data / "paper.sqlite"
    if path.resolve()!=path:
        raise ValueError("Linked ledger")
    if not path.exists():
        return {}, [], [], None
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True, timeout=0.5)) as db:
        rows = db.execute("SELECT t,state,audit FROM cycles ORDER BY t DESC LIMIT 1440").fetchall()
    state, chart, trades, changes = {}, [], [], []
    for t,raw,audit in reversed(rows):
        state = json.loads(raw)
        if chart and t-chart[-1][0] == MINUTE:
            changes.append(state["equity"]/chart[-1][1]-1)
        chart.append([t,state["equity"]])
        events = json.loads(audit)
        for p, event in events.items():
            order = event["order"]
            if order["units"]:
                trades.append([t,p,order["units"],order["price"],event["fee"]])
    if state:
        state["marked_open_pnl"] = state["pnl"]-state["realized"]
        state["decisions"] = {p:dict(reason=e["order"]["reason"],
            status=e.get("execution",{}).get("status","legacy")) for p,e in events.items()}
    sigma = statistics.stdev(changes) if len(changes)>1 else 0
    return state,chart,trades[-30:],statistics.mean(changes)/sigma if sigma else None


def availability(storage,status,now):
    from .continuity import valid_path
    health = []
    cutoff = status.get("cutoff_ms")
    for pair in PAIRS:
        pair_status = status.get("pairs",{}).get(pair,{})
        observed = pair_status.get("quote",{}).get("observed_ms")
        age = now-observed/1000 if type(observed) is int else None
        current = (status.get("complete") is True and pair_status.get("complete") is True
                   and type(cutoff) is int and type(observed) is int and cutoff<=observed
                   and 0<=now-cutoff/1000<150 and 0<=age<150 and not status.get("error"))
        health.append(dict(pair=pair,age=age,available=current))
    try:
        path = valid_path(storage.data/"spot-retry-until")
        retry = float(path.read_text()) if path.exists() and path.stat().st_size<=32 else 0
        if path.exists() and not 0<retry<1e14:
            raise ValueError("Invalid throttle receipt")
        wait = max(0,retry-now)
    except (OSError,ValueError):
        wait = None
    return dict(feeds=health,wait_seconds=wait)


def snapshot(storage, prior=None):
    status = load(storage.data / "status.json")
    state,chart,trades,sharpe = ledger(storage)
    idle,total,ram = resources()
    cpu = None if not prior or total<=prior[1] else max(0,min(1,1-(idle-prior[0])/(total-prior[1])))
    logs = storage.root / "logs/collector.log"
    recent = []
    if logs.exists() and logs.resolve()==logs:
        with logs.open("rb") as stream:
            stream.seek(max(0, logs.stat().st_size-4096))
            recent = stream.read(4096).decode("utf8","replace").splitlines()[-12:]
    now = time.time()
    age = now-status["started"] if status else None
    marker = load(storage.data / "running.json")
    running = marker.get("command") == "run" and age is not None and 0 <= age < 150
    scanner = load(storage.data / "scanner.json")
    scores = load(storage.root / "reports/discovery-v1/summary.json").get("summary",{})
    # Cache only the display measurement. Disk admission always measures synchronously.
    tick = time.monotonic()
    if prior and len(prior)==4 and 0<=tick-prior[2]<30:
        measured,disk = prior[2:]
    else:
        measured,disk = tick,storage.measure()
    eligible = (running and status.get("soak",{}).get("passed") is True
                and not any((storage.data/name).exists() for name in ("HALT","STOP","STOP-OBSERVER")))
    health = availability(storage,status,now)
    health["alerts"] = [q["pair"]+" feed stale or unavailable" for q in health["feeds"] if not q["available"]]
    if health["wait_seconds"]!=0:
        health["alerts"].append("Exchange throttle in effect or unreadable")
    if disk["available"]<8*1024**2:
        health["alerts"].append("Storage admission blocked")
    return dict(running=running,age=age,marker=bool(marker),now=now,halted=(storage.data/"HALT").exists(),
                availability=health,settings=dict(reserve_mib=storage.policy.reserve_mib,
                budget_mib=storage.policy.budget_mib,history_minutes=storage.policy.history_minutes,
                pages_per_cycle=storage.policy.pages_per_cycle,log_copies=storage.policy.log_copies),
                evidence=evidence(storage,now,load,eligible),
                status=status,state=state,chart=chart,trades=trades,sharpe=sharpe,logs=recent,
                archive=load(storage.data/"study-A.json"),models=load(storage.data/"study-B.json"),
                watch=scanner.get("watchlist",[])[:8],watch_time=scanner.get("observed_ms"),
                search=scores,resources=dict(cpu=cpu,ram=ram,disk_age=tick-measured,**disk)), (idle,total,measured,disk)


def server(storage, port=8787):
    nonce = secrets.token_urlsafe(24)
    html = (Path(__file__).with_name("dashboard.html")).read_text(encoding="utf8").replace("@NONCE@",nonce)
    child = None
    prior = None

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            # Request paths and headers can contain control values. Never emit them.
            return None

        def reply(self,payload,status=200,kind="application/json"):
            body = (payload if kind.startswith("text/") else json.dumps(payload,allow_nan=False)).encode()
            self.send_response(status)
            self.send_header("Content-Type",kind+"; charset=utf-8")
            self.send_header("Content-Security-Policy",
                             f"default-src 'none'; style-src 'nonce-{nonce}'; script-src 'nonce-{nonce}'; "
                             "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            return self.headers.get("Host")==f"{HOST}:{self.server.server_port}"

        def do_GET(self):
            nonlocal prior
            if not self.allowed():
                return self.reply({},403)
            if self.path=="/":
                return self.reply(html,kind="text/html")
            if self.path!="/api":
                return self.reply({},404)
            try:
                data, prior = snapshot(storage, prior)
                self.reply(data)
            except (ValueError, OSError, sqlite3.Error, KeyError, TypeError):
                self.reply({"error":"Snapshot unavailable"},503)

        def do_POST(self):
            nonlocal child
            if (not self.allowed() or self.headers.get("Origin")!=f"http://{HOST}:{self.server.server_port}"
                    or not secrets.compare_digest(self.headers.get("X-Apex","").encode(),nonce.encode())
                    or self.headers.get("Content-Length","0")!="0"):
                return self.reply({},403)
            if self.path=="/halt":
                (storage.data/"HALT").touch()
            elif self.path=="/stop":
                (storage.data/"STOP").touch()
                (storage.data/"STOP-JOB").touch()
            elif self.path=="/start":
                from .watchdog import arm,occupied,read
                if ((child and child.poll() is None) or occupied(storage,"writer")
                        or occupied(storage,"watch-run") or any((storage.data/k).exists()
                        for k in ("HALT","PAUSE-SERVICE","running.json"))):
                    return self.reply({"error":"Check active writer, service pause or halt"},409)
                try:
                    events = read(storage.data/"supervise-run.json",[])
                    if (storage.data/"STOP").exists():
                        arm(storage,"run")
                    elif events and events[-1]["event"] not in ("armed","launch","unexpected_exit"):
                        return self.reply({"error":"Review supervisor state"},409)
                    child = subprocess.Popen([sys.executable,"-E","-B","-m","apex","watch-run"],
                        cwd=storage.root,env=dict(os.environ,APEX_AUTOMATIC="1"),
                        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                except (OSError,ValueError,RuntimeError,sqlite3.Error,KeyError,TypeError):
                    return self.reply({"error":"Supervisor review required"},409)
            else:
                return self.reply({},404)
            self.reply({"accepted":True})

    class LocalServer(HTTPServer):
        def get_request(self):
            sock,addr = super().get_request()
            sock.settimeout(3)
            return sock,addr

    return LocalServer((HOST,port), Handler)


def main():
    configure()
    with server(Storage()) as service:
        print("http://127.0.0.1:8787",flush=True)
        try:
            service.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
