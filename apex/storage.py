"""Disk admission, atomic publication and one collector per workspace."""
import gzip
import json
import logging
import logging.handlers
import os
import re
import shutil
import stat
import time
import tomllib
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIB = 1 << 20


@dataclass(frozen=True)
class Policy:
    budget_mib: int = 10240
    reserve_mib: int = 20480
    cache_days: int = 7
    log_copies: int = 5
    rolling_checkpoints: int = 3
    history_minutes: int = 1440
    pages_per_cycle: int = 6

    def __post_init__(self):
        if any(type(n) is not int or n < 1 for n in vars(self).values()):
            raise ValueError("Expected positive integer settings")
        if self.pages_per_cycle > 20 or self.history_minutes > 525600:
            raise ValueError("Excessive download settings")


def configure(root=ROOT):
    for key, name in {"TMP": ".cache/tmp", "TEMP": ".cache/tmp", "TMPDIR": ".cache/tmp",
                      "PIP_CACHE_DIR": ".cache/pip", "HF_HOME": ".cache/hf",
                      "TORCH_HOME": ".cache/torch", "OLLAMA_MODELS": "models/ollama",
                      "XDG_CACHE_HOME": ".cache"}.items():
        os.environ[key] = str(root / name)
    (root / ".cache/tmp").mkdir(exist_ok=True, parents=True)


def publish(path, data):
    temp = path.with_suffix(path.suffix + ".part")
    with temp.open("wb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, path)


class LowSpace(RuntimeError):
    pass


class Storage:
    def __init__(self, root=ROOT, policy=None):
        self.root = root
        self.policy = policy or Policy(**tomllib.loads((root / "configs/storage.toml").read_text()))
        self.data = root / "data"
        self.data.mkdir(exist_ok=True)

    def measure(self):
        used = 0
        for name in ("data", "models", "logs", "reports", "checkpoints", ".cache"):
            folder = self.root / name
            if folder.is_symlink() or folder.is_junction():
                raise ValueError("Unexpected storage link")
            pending = [folder]
            while pending:
                try:
                    scan = os.scandir(pending.pop())
                except FileNotFoundError:
                    continue
                with scan:
                    for entry in scan:
                        try:
                            # Windows directory listings can lag the size of open log files.
                            meta = (os.stat(entry.path,follow_symlinks=False) if os.name=="nt"
                                    else entry.stat(follow_symlinks=False))
                        except FileNotFoundError:
                            # An atomic publisher can replace a .part file during a scan.
                            continue
                        if (stat.S_ISLNK(meta.st_mode) or
                                getattr(meta,"st_file_attributes",0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                            raise ValueError("Unexpected nested storage link")
                        if stat.S_ISDIR(meta.st_mode):
                            pending.append(entry.path)
                        elif stat.S_ISREG(meta.st_mode):
                            used += meta.st_size
        free = shutil.disk_usage(self.root).free
        available = min(self.policy.budget_mib * MIB - used, free - self.policy.reserve_mib * MIB)
        return dict(used=used, free=free, available=available)

    def admit(self):
        status = self.measure()
        if status["available"] < 8 * MIB:
            raise LowSpace("Storage reserve reached")
        return min(self.policy.pages_per_cycle, max(1, status["available"] // (32 * MIB)))

    def maintain(self):
        # Only disposable namespaces. Production models and research results never expire.
        for name, pattern in ((".cache/scratch", r"apex-[0-9a-f]{32}\.tmp"),
                              ("checkpoints/rolling", r"step-[0-9]{12}\.ckpt")):
            folder = self.root / name
            if folder.resolve() != folder or not folder.is_dir():
                continue
            files = sorted((p for p in folder.iterdir() if re.fullmatch(pattern, p.name)
                            and not p.is_symlink() and p.is_file()), reverse=True)
            if name.startswith("checkpoints"):
                files = files[self.policy.rolling_checkpoints:]
            else:
                files = [p for p in files if time.time() - p.stat().st_mtime > 86400 * self.policy.cache_days]
            for path in files:
                path.unlink()

    @contextmanager
    def lock(self, name):
        if name not in ("writer","backup","observer","maintenance","allocation","watch-run","watch-observe","service","intelligence","research","throttle","depth","council"):
            raise ValueError("Unknown lock")
        path = self.data / (name+".lock")
        if path.resolve()!=path:
            raise ValueError("Linked lock")
        with path.open("a+b") as handle:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield

    @contextmanager
    def writer(self, command="job"):
        with self.lock("writer"):
            marker = self.data / "running.json"
            interrupted = marker.exists()
            publish(marker, json.dumps({"pid": os.getpid(), "command":command}).encode())
            yield interrupted
            marker.unlink()

    def logger(self):
        folder = self.root / "logs"
        folder.mkdir(exist_ok=True)
        handler = logging.handlers.RotatingFileHandler(
            folder / "collector.log", maxBytes=MIB, backupCount=self.policy.log_copies)
        handler.namer = lambda name: name + ".gz"

        def rotate(source, target):
            with open(source, "rb") as src, gzip.open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            os.remove(source)

        handler.rotator = rotate
        handler.setFormatter(logging.Formatter("%(created).3f %(levelname)s %(message)s"))
        logger = logging.Logger("collector")
        logger.addHandler(handler)
        return logger
