"""Scheduled local work. One approved study at most per invocation."""
import os
import sys
from pathlib import Path


def run():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0,str(root))
    for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","BLIS_NUM_THREADS"):
        os.environ[key] = "1"
    from apex.research_queue import main
    return main(automatic=True)


if __name__=="__main__":
    run()
