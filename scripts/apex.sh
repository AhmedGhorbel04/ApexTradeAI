#!/bin/sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/.cache/tmp" PIP_CACHE_DIR="$PWD/.cache/pip" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR"
case "${1:-sync}" in
  setup)
    python3.13 -c 'import shutil,sys; sys.exit(shutil.disk_usage(".").free <= 21*2**30)'
    test -x .venv/bin/python || python3.13 -m venv .venv
    .venv/bin/python scripts/audit.py
    .venv/bin/python -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes -r requirements.txt -r requirements-ml.txt
    exec .venv/bin/python -m pip check ;;
  test) exec .venv/bin/python -m unittest discover -s tests -v ;;
  *) exec .venv/bin/python -m apex "$@" ;;
esac
