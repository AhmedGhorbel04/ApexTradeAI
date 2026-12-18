"""Run via an interactive, least-privilege scheduled task. No network in this parent."""
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0,str(root))
    for name in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS"):
        os.environ[name] = "1"
    from apex.watchdog import serve
    serve()
