"""One canonical Parquet file per UTC day and pair. Single writer required."""
import hashlib
import json
import os

import duckdb

from .market import DAY, MINUTE, candle, symbol
from .storage import publish


class History:
    def __init__(self, storage):
        self.storage = storage
        self._validated = {}
        self.db = duckdb.connect(config={"threads": 2, "memory_limit": "256MB",
                                         "autoload_known_extensions": False,
                                         "autoinstall_known_extensions": False,
                                         "temp_directory": str(storage.root / ".cache/duckdb")})

    def path(self, pair, day):
        return self.storage.data / f"{symbol(pair)}-{day}.parquet"

    def day(self, pair, day):
        path = self.path(pair, day)
        if not path.exists():
            return {}
        rows = self.db.execute("SELECT t,o,h,l,c,v FROM read_parquet(?) ORDER BY t", [str(path)]).fetchall()
        records = {r[0]: candle(r) for r in rows}
        if len(rows) != len(records) or any(t // DAY != day for t in records):
            raise ValueError("Corrupt partition")
        return records

    def write(self, pair, day, records):
        self.storage.admit()
        path = self.path(pair, day)
        temp = path.with_suffix(".parquet.part")
        columns = [list(col) for col in zip(*records.values())]
        self.db.execute("""COPY (
            SELECT unnest(?::BIGINT[]) AS t, unnest(?::DOUBLE[]) AS o,
                   unnest(?::DOUBLE[]) AS h, unnest(?::DOUBLE[]) AS l,
                   unnest(?::DOUBLE[]) AS c, unnest(?::DOUBLE[]) AS v ORDER BY t
            ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)""", [*columns, str(temp)])
        with temp.open("rb+") as handle:
            os.fsync(handle.fileno())
        os.replace(temp, path)

    def sync(self, source, pair, stop, *, earlier_start=None):
        if type(stop) is not int or stop % MINUTE or stop <= 0:
            raise ValueError("Invalid cutoff")
        pages = self.storage.admit()
        anchor = self.storage.data / (symbol(pair) + ".json")
        start = stop - self.storage.policy.history_minutes * MINUTE
        if earlier_start is not None:
            if (type(earlier_start) is not int or earlier_start % MINUTE
                    or not 0 < stop - earlier_start <= 366 * DAY):
                raise ValueError("Invalid backfill")
            start = min(start, earlier_start)
        if anchor.exists():
            state = json.loads(anchor.read_text())
            if (type(state["start"]) is not int or type(state["end"]) is not int
                    or not 0 < state["start"] <= state["end"] <= stop
                    or state["start"] % MINUTE or state["end"] % MINUTE):
                raise ValueError("Invalid history bounds")
            start = min(start, state["start"])
        # Persist intent before fetching. A crash leaves an idempotent gap to repair.
        publish(anchor, json.dumps(dict(start=start, end=stop)).encode())
        inserted = 0
        for day in range(start // DAY, (stop - 1) // DAY + 1):
            # Reuse only a full UTC day whose bytes we verified in this process.
            path = self.path(pair, day)
            full = (day+1)*DAY <= stop
            if full and path.exists() and path in self._validated:
                with path.open("rb") as handle:
                    if hashlib.file_digest(handle, "sha256").digest() == self._validated[path]:
                        continue
            self._validated.pop(path, None)
            records = self.day(pair, day)
            if any(t >= stop for t in records):
                raise ValueError("Future candle in cache")
            cursor = max(start, day * DAY)
            end = min(stop, (day + 1) * DAY)
            while cursor < end:
                if cursor in records:
                    cursor += MINUTE
                    continue
                if not pages:
                    return inserted, False
                self.storage.admit()
                until = min(cursor + 500 * MINUTE, end)
                until = min((t for t in records if cursor < t < until), default=until)
                new = {}
                for raw in source.candles(pair, cursor, until):
                    row = candle(raw)
                    t = row[0]
                    if not cursor <= t < until or (t in new and row != new[t]):
                        raise ValueError("Conflicting or out-of-range bar")
                    new[t] = row
                if len(new) != (until - cursor) // MINUTE:
                    raise ValueError("Missing minute")
                records.update(new)
                self.write(pair, day, records)
                inserted += len(new)
                pages -= 1
                cursor = until
            if full and len(records)==1440:
                with path.open("rb") as handle:
                    self._validated[path] = hashlib.file_digest(handle, "sha256").digest()
        return inserted, True

    def bars(self, pair, start, stop, minutes=1):
        if minutes not in (1, 5, 15, 60, 240, 1440) or start >= stop:
            raise ValueError("Invalid timeframe")
        paths = [str(self.path(pair, d)) for d in range(start // DAY, (stop - 1) // DAY + 1)
                 if self.path(pair, d).exists()]
        if not paths:
            return []
        return self.db.execute("""
            SELECT t // ? * ? AS bucket, first(o ORDER BY t), max(h), min(l),
                   last(c ORDER BY t), sum(v)
            FROM read_parquet(?) WHERE t >= ? AND t < ?
            GROUP BY bucket HAVING count(*) = ? AND count(DISTINCT t) = ?
            ORDER BY bucket""", [minutes * MINUTE, minutes * MINUTE, paths, start, stop,
                                 minutes, minutes]).fetchall()
