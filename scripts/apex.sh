#!/bin/sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/.cache/tmp" PIP_CACHE_DIR="$PWD/.cache/pip-linux" PYTHONDONTWRITEBYTECODE=1
venv=.venv-linux
if test -x .venv/bin/python && ! test -x .venv-linux/bin/python; then venv=.venv; fi
py="$venv/bin/python"
mkdir -p "$TMPDIR"
case "${1:-sync}" in
  setup)
    if command -v python3.13 >/dev/null; then python=python3.13; else python=python3; fi
    "$python" -c 'import shutil,sys; sys.exit(sys.version_info[:2] not in [(3,13),(3,14)] or shutil.disk_usage(".").free <= 21*2**30)'
    test -x "$py" || "$python" -m venv --without-pip --copies "$venv"
    "$py" scripts/audit.py
    if ! "$py" -m pip --version >/dev/null 2>&1; then
      "$py" scripts/bootstrap.py
    fi
    "$py" -m pip install --no-compile --disable-pip-version-check --only-binary=:all: --require-hashes -r requirements.txt -r requirements-ml.txt
    exec "$py" -m pip check ;;
  test) exec "$py" -m unittest discover -s tests -v ;;
  *) exec "$py" -m apex "$@" ;;
esac
