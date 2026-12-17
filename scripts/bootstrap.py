"""Install only the lock-verified pip wheel in a local Linux venv without ensurepip."""
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path


def bootstrap():
    root = Path(__file__).resolve().parents[1]
    if sys.prefix == sys.base_prefix or Path(sys.prefix).resolve().parent != root:
        raise ValueError("Expected the project virtual environment")
    line = next(x for x in (root/"requirements.txt").read_text().splitlines() if x.startswith("pip=="))
    version = line.split()[0][5:]
    filename = f"pip-{version}-py3-none-any.whl"
    folder = root / ".cache/wheels"
    folder.mkdir(exist_ok=True, parents=True)
    wheel = folder / filename
    if not wheel.exists():
        with urllib.request.urlopen(f"https://pypi.org/pypi/pip/{version}/json",timeout=15) as response:
            release = json.load(response)
        url = next(f["url"] for f in release["urls"] if f["filename"] == filename and not f["yanked"])
        if not url.startswith("https://files.pythonhosted.org/"):
            raise ValueError("Unexpected host")
        with urllib.request.urlopen(url,timeout=30) as response:
            data = response.read(10_000_000)
    else:
        data = wheel.read_bytes()
    if "--hash=sha256:"+hashlib.sha256(data).hexdigest() not in line.split():
        raise ValueError("Unapproved pip bootstrap")
    if not wheel.exists():
        wheel.write_bytes(data)
    subprocess.run([sys.executable,"-m","pip","install","--no-index","--no-deps","--no-compile",
                    "--ignore-installed",str(wheel)],env=dict(os.environ,PYTHONPATH=str(wheel)),check=True)


if __name__ == "__main__":
    bootstrap()
