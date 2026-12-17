"""Review the staged snapshot without printing suspected credentials."""
import re
import subprocess
from pathlib import PurePosixPath


def git(*args):
    return subprocess.check_output(["git", *args])


def review():
    pattern = re.compile(
        rb"-----BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[a-z0-9]{20,}|github_pat_\w{30,}"
        rb"|AKIA[0-9A-Z]{16}|sk-[\w-]{20,}|://[^/\s]+:[^/\s]+@"
        rb"|(?:password|api[_-]?key|secret|token)\s*[:=]\s*['\"]?[\w./+-]{8,}", re.I
    )
    for name in git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMRT").split(b"\0"):
        if not name:
            continue
        path = PurePosixPath(name.decode())
        data = git("show", ":" + str(path))
        if (len(data) > 500_000 or b"\0" in data or pattern.search(data)
                or (path.name.startswith(".env") and str(path) != ".env.example")
                or path.suffix.lower() in {".pem", ".key", ".log", ".db", ".parquet", ".pkl"}):
            raise SystemExit(f"Review blocked: {path}")
    print("Staged content checks passed")


if __name__ == "__main__":
    review()
