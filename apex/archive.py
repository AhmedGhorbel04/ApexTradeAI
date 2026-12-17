"""Immutable hourly research pages, outside the minute collector's namespace."""
import hashlib
import json
import os
from datetime import UTC, datetime

from .market import DAY, MINUTE, PAIRS, candle, symbol
from .storage import publish

HOUR = MINUTE * 60
START = int(datetime(2025, 12, 1, tzinfo=UTC).timestamp() * 1000)
PAGE = 480
MODEL_START = START - 360 * DAY
ALLOCATION_START = MODEL_START - 360 * DAY


def digest(obj):
    return hashlib.sha256(json.dumps(obj, allow_nan=False, sort_keys=True).encode()).hexdigest()


def validate(rows, start):
    if len(rows) != PAGE:
        raise ValueError("Missing hours")
    normalized = [candle(r) for r in rows]
    if any(r[0] != start + i * HOUR for i, r in enumerate(normalized)):
        raise ValueError("Hours not continuous")
    return normalized


def page(history, pair, offset, feed=None, origin=START):
    start = origin + offset * DAY
    storage = history.storage
    folder = storage.data / "hourly"
    folder.mkdir(exist_ok=True)
    path = folder / f"{symbol(pair)}-{start}.parquet"
    seal = path.with_suffix(".json")
    if not path.exists():
        if seal.exists() or feed is None:
            raise ValueError("Missing sealed data")
        storage.admit()
        rows = validate(feed.hourly(pair, start, PAGE), start)
        temp = path.with_suffix(".part")
        columns = [list(values) for values in zip(*rows)]
        history.db.execute("""COPY (SELECT unnest(?::BIGINT[]) AS t,
            unnest(?::DOUBLE[]) AS o, unnest(?::DOUBLE[]) AS h,
            unnest(?::DOUBLE[]) AS l, unnest(?::DOUBLE[]) AS c,
            unnest(?::DOUBLE[]) AS v) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)""",
                           [*columns, str(temp)])
        with temp.open("rb+") as stream:
            os.fsync(stream.fileno())
        os.replace(temp, path)
    rows = validate(history.db.execute(
        "SELECT t,o,h,l,c,v FROM read_parquet(?) ORDER BY t", [str(path)]).fetchall(), start)
    stamps = [digest(rows[i:i+24]) for i in range(0, PAGE, 24)]
    if seal.exists():
        if json.loads(seal.read_text()) != stamps:
            raise ValueError("Historical checksum mismatch")
    elif feed is None:
        raise ValueError("Unsealed page")
    else:
        publish(seal, json.dumps(stamps).encode())
    return rows


def backfill(history, feed, stopped, origin=START, days=360):
    if days % 20 or not 20 <= days <= 360 or origin % DAY or origin + days * DAY > feed.cutoff():
        raise ValueError("Invalid research range")
    hashes = {}
    for pair in PAIRS:
        hashes[pair] = []
        for offset in range(0, days, 20):
            if stopped():
                return {"interrupted": True, "completed": sum(map(len, hashes.values()))}
            hashes[pair].append(digest(page(history, pair, offset, feed, origin)))
    return dict(hours=days*24*len(PAIRS), dataset=digest(hashes))


def read(history, pair, first, end, origin=START):
    if not 0 <= first < end <= 360:
        raise ValueError("Invalid study slice")
    rows = []
    for offset in range(first // 20 * 20, end, 20):
        block = page(history, pair, offset, origin=origin)
        rows.extend(block[max(0, first-offset)*24:(end-offset)*24])
    return rows
