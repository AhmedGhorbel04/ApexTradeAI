@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
set "TEMP=%CD%\.cache\tmp"
set "TMP=%TEMP%"
set "TMPDIR=%TEMP%"
set "PIP_CACHE_DIR=%CD%\.cache\pip"
set "PYTHONDONTWRITEBYTECODE=1"
set "OMP_NUM_THREADS=1"
set "OPENBLAS_NUM_THREADS=1"
set "MKL_NUM_THREADS=1"
if not exist "%TEMP%" mkdir "%TEMP%"
if /I "%~1"=="setup" goto setup
if /I "%~1"=="test" goto test
".venv\Scripts\python.exe" -m apex %*
exit /b %ERRORLEVEL%
:test
".venv\Scripts\python.exe" -m unittest discover -s tests -v
exit /b %ERRORLEVEL%
:setup
python -c "import sys,shutil;sys.exit(0 if sys.version_info[:2]==(3,13) and shutil.disk_usage('.').free>21*2**30 else 1)" || exit /b 1
if not exist .venv\Scripts\python.exe python -m venv .venv
".venv\Scripts\python.exe" scripts\audit.py || exit /b 1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes -r requirements.txt -r requirements-ml.txt || exit /b 1
".venv\Scripts\python.exe" -m pip check
