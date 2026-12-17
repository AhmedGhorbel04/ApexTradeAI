"""Point-in-time history for future forward screening evaluation, never backdated."""
import json
import os

import duckdb

from .market import DAY


def archive(storage, result):
    write_point(storage,result,"universe")


def partition(storage,name):
    if name not in ("universe","context-history","trend-history"):
        raise ValueError("Unsupported partition")
    path = storage.data/name
    if path.resolve()!=path:
        raise ValueError("Untrusted partition path")
    return path


def write_point(storage, result, name):
    storage.admit()
    folder = partition(storage,name)
    folder.mkdir(exist_ok=True)
    t = result["observed_ms"]
    path = folder / f"day-{t//DAY}.parquet"
    temp = path.with_suffix(".part")
    if temp.is_symlink() or path.is_symlink():
        raise ValueError("Linked point data")
    payload = json.dumps(result,allow_nan=False,sort_keys=True)
    with duckdb.connect(config={"threads":1,"memory_limit":"128MB",
                                "autoinstall_known_extensions":False,
                                "autoload_known_extensions":False,
                                "temp_directory":str(storage.root/".cache/duckdb")}) as db:
        db.execute("CREATE TABLE points(t BIGINT PRIMARY KEY, payload VARCHAR)")
        if path.exists():
            db.execute("INSERT INTO points SELECT * FROM read_parquet(?)", [str(path)])
            existing = db.execute("SELECT payload FROM points WHERE t=?",[t]).fetchone()
            if existing:
                if existing[0]!=payload:
                    raise ValueError("Conflicting observation")
                return
        db.execute("INSERT INTO points VALUES(?,?)",[t,payload])
        db.execute("COPY (SELECT * FROM points ORDER BY t) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",
                   [str(temp)])
    with temp.open("rb+") as out:
        os.fsync(out.fileno())
    os.replace(temp,path)


def as_of(history,t,ttl=300000):
    return read_point(history,t,ttl,"universe")


def read_point(history,t,ttl,name):
    if not 0<ttl<=900000:
        raise ValueError("Invalid TTL")
    for day in (t//DAY, t//DAY-1):
        path = partition(history.storage,name) / f"day-{day}.parquet"
        if path.is_symlink():
            raise ValueError("Linked point data")
        if path.exists():
            row = history.db.execute("""SELECT payload,t FROM read_parquet(?)
                WHERE t BETWEEN ? AND ? ORDER BY t DESC LIMIT 1""",[str(path),t-ttl,t]).fetchone()
            if row:
                result = json.loads(row[0])
                if result["observed_ms"]!=row[1] or not 0<=t-result["observed_ms"]<=ttl:
                    raise ValueError("Untrusted time")
                return result
    return None
