"""Compare earlier UTC aggregates against native spot candles, outside the holdout."""
import hashlib
import json
import math

from .market import DAY, MINUTE, PAIRS
from .storage import publish


def verify(history, source):
    storage = history.storage
    storage.admit()
    manifest = storage.data / "development.json"
    if not manifest.exists():
        raise ValueError("Run sync and replay first")
    end = json.loads(manifest.read_text())["stop"] // DAY * DAY
    start = end - DAY
    cutoff = source.cutoff()
    result = dict(start=start, end=end, pairs={})
    for pair in PAIRS:
        count, complete = history.sync(source, pair, cutoff, earlier_start=start)
        if not complete:
            raise ValueError("Backfill pending, repeat verification")
        bars = history.bars(pair, start, end)
        if len(bars) != 1440:
            raise ValueError("Incomplete UTC day")
        digest = hashlib.sha256(json.dumps(bars).encode()).hexdigest()
        checks = []
        for minutes in (5, 15, 60, 240, 1440):
            local = history.bars(pair, start, start + minutes * MINUTE, minutes)
            native = source.reference(pair, start, minutes)
            if (len(local) != 1 or local[0][:5] != native[:5]
                    or not math.isclose(local[0][5], native[5], rel_tol=1e-10, abs_tol=1e-8)):
                raise ValueError(f"Aggregate mismatch {pair} {minutes}")
            checks.append(minutes)
        result["pairs"][pair] = dict(inserted=count, sha256=digest, checked=checks)
    folder = storage.root / "reports"
    folder.mkdir(exist_ok=True)
    path = folder / f"verified-{start}.json"
    if path.exists():
        prior = json.loads(path.read_text())
        if any(prior["pairs"][p]["sha256"] != result["pairs"][p]["sha256"] for p in PAIRS):
            raise ValueError("Verified history changed")
    else:
        publish(path, json.dumps(result).encode())
    return result
