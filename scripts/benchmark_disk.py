"""Compare two live, uncached storage scans. Never write or delete project state."""
import json
import statistics
import time

from apex.storage import Storage


def prior(root):
    return sum(p.stat().st_size for folder in ("data","models","logs","reports","checkpoints",".cache")
               for p in (root/folder).rglob("*") if p.is_file() and not p.is_symlink())


def benchmark():
    store = Storage()
    samples = []
    for i in range(18):
        start = time.perf_counter()
        a = prior(store.root) if i%2==0 else store.measure()["used"]
        middle = time.perf_counter()
        b = store.measure()["used"] if i%2==0 else prior(store.root)
        end = time.perf_counter()
        if a==b:
            elapsed = (middle-start,end-middle)
            samples.append(elapsed if i%2==0 else elapsed[::-1])
    if len(samples)<9:
        raise ValueError("Insufficient pairs with identical disk usage")
    old,new = (statistics.median(v)*1000 for v in zip(*samples))
    return dict(matched=len(samples),prior_ms=old,current_ms=new,speedup=old/new)


if __name__=="__main__":
    print(json.dumps(benchmark()))
