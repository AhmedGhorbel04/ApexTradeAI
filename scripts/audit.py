"""Check pinned wheels against PyPI advisories and release digests before install."""
import concurrent.futures
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "requirements.txt"


def check(pin):
    name, version = pin.split("==")
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", name + version):
        raise ValueError("Invalid pin")
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=15) as r:
        data = json.load(r)
    issues = [v["id"] for v in data["vulnerabilities"] if not v.get("withdrawn")]
    if issues:
        raise ValueError(f"{pin} advisory {issues}")
    hashes = sorted({"--hash=sha256:" + f["digests"]["sha256"] for f in data["urls"]
                     if not f["yanked"] and f["filename"].endswith(".whl")
                     and any(x in f["filename"] for x in ("win_amd64", "manylinux", "none-any"))
                     and ("x86_64" in f["filename"] or "manylinux" not in f["filename"])
                     and any(x in f["filename"] for x in ("cp313-", "abi3-", "py3-", "py2.py3-"))})
    if not hashes:
        raise ValueError(f"No wheels for {pin}")
    marker = {"winloop": ' ; sys_platform == "win32"', "uvloop": ' ; sys_platform == "linux"'}
    return " ".join([pin + marker.get(name, ""), *hashes])


def main():
    generate = sys.argv[1:] == ["--from-report"]
    if generate:
        plan = json.loads((ROOT / ".cache/plan.json").read_text())["install"]
        pins = [p["metadata"]["name"] + "==" + p["metadata"]["version"] for p in plan]
        pins.append("uvloop==0.23.0")
    else:
        locks = [LOCK, ROOT / "requirements-ml.txt"]
        lines = [line for path in locks for line in path.read_text().splitlines()]
        pins = [line.split()[0] for line in lines]
        if len(set(pins)) != len(pins):
            raise ValueError("Duplicate pins")
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        output = "\n".join(pool.map(check, sorted(pins))) + "\n"
    if generate:
        for item in plan:
            if item["download_info"]["archive_info"]["hashes"]["sha256"] not in output:
                raise ValueError("Unknown wheel")
        LOCK.write_text(output, newline="\n")
    elif sorted(output.splitlines()) != sorted(lines):
        raise ValueError("Wheel set changed, review lock")
    print(len(pins), "releases checked")


if __name__ == "__main__":
    main()
