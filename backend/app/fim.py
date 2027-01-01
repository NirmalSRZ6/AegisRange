"""Only a fixed flat test directory. A read failure is never a missing-file verdict."""

import hashlib
import os
import stat
from pathlib import Path
from typing import Any

from app.lab import Problem

FILES = ("sample.json", "signal.txt", "rules.txt")
LIMIT = 262144


def link(s: os.stat_result) -> bool:
    return stat.S_ISLNK(s.st_mode) or bool(
        getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def directory(root: Path, name: str, create: bool) -> Path:
    p = root / name
    if name not in (".integrity-lab", ".endpoint-local") or link(root.lstat()):
        raise Problem("Invalid project root")
    if create:
        p.mkdir(exist_ok=True)
    if link(p.lstat()) or not p.is_dir() or p.resolve().parent != root.resolve():
        raise Problem("Directory boundary rejected")
    return p


def scan(root: Path, files: list[str]) -> dict[str, dict[str, Any]]:
    if (
        not files
        or len(files) > len(FILES)
        or len(set(files)) != len(files)
        or not set(files) <= set(FILES)
    ):
        raise Problem("Invalid file scope", 422)
    folder = directory(root, ".integrity-lab", False)
    out = {}
    for name in files:
        path = folder / name
        try:
            before = path.lstat()
        except FileNotFoundError:
            continue
        if (
            link(before)
            or not stat.S_ISREG(before.st_mode)
            or before.st_nlink != 1
            or before.st_size > LIMIT
            or path.resolve().parent != folder.resolve()
        ):
            raise Problem("Unsafe file or size limit exceeded")
        with path.open("rb") as stream:
            stat1 = os.fstat(stream.fileno())
            if not os.path.samestat(before, stat1) or stat1.st_nlink != 1:
                raise Problem("File changed during verification")
            raw = stream.read(LIMIT + 1)
            stat2 = os.fstat(stream.fileno())
            if (
                len(raw) > LIMIT
                or len(raw) != before.st_size
                or stat2.st_mtime_ns != before.st_mtime_ns
                or not os.path.samestat(path.lstat(), stat2)
            ):
                raise Problem("Retry after file activity stops")
        out[name] = dict(
            size=len(raw), modified=stat2.st_mtime_ns, sha256=hashlib.sha256(raw).hexdigest()
        )
    return out


def compare(base: dict[str, dict[str, Any]], current: dict[str, dict[str, Any]]) -> dict[str, str]:
    return {
        name: (
            "Added"
            if name not in base
            else "Missing"
            if name not in current
            else "Modified"
            if base[name]["sha256"] != current[name]["sha256"]
            else "Metadata changed"
            if base[name] != current[name]
            else "Unchanged"
        )
        for name in sorted(set(base) | set(current))
    }
