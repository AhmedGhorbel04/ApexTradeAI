"""Compare cold and warm sync of a synthetic 60-day archive."""
import json
import statistics
import tempfile
import time
from pathlib import Path

from apex.history import History
from apex.market import DAY, MINUTE, PAIRS
from apex.storage import Policy, Storage, configure


def benchmark():
    configure()
    with tempfile.TemporaryDirectory() as tmp:
        history = History(Storage(Path(tmp),Policy(history_minutes=60*1440)))
        try:
            for d in range(20000,20060):
                rows = {t:(t,100,101,99,100+0.001*(i%900),300+i)
                        for i,t in enumerate(range(d*DAY,(d+1)*DAY,MINUTE))}
                history.write(PAIRS[0],d,rows)
            elapsed = []
            for _ in range(6):
                start = time.perf_counter()
                if history.sync(None,PAIRS[0],20060*DAY)!=(0,True):
                    raise ValueError("Unexpected data change")
                elapsed.append(time.perf_counter()-start)
            return dict(rows=86400,first=elapsed[0],warm_median=statistics.median(elapsed[1:]))
        finally:
            history.db.close()


if __name__ == "__main__":
    print(json.dumps(benchmark()))
