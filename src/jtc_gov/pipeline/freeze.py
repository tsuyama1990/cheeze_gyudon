import hashlib
import subprocess
from pathlib import Path

PORCELAIN_PATH_START = 3
IGNORED_PART = "__pycache__"


def uncommitted(root: Path, paths: tuple[str, ...]) -> list[str]:
    if not paths:
        return []
    out = subprocess.run(  # noqa: S603
        ["git", "status", "--porcelain", "--untracked-files=all", "--", *paths],  # noqa: S607
        capture_output=True,
        text=True,
        cwd=root,
        check=True,
    ).stdout
    return [line[PORCELAIN_PATH_START:] for line in out.splitlines()]


def _files(root: Path, entry: str) -> list[Path]:
    path = root / entry
    if path.is_dir():
        return sorted(f for f in path.rglob("*") if f.is_file() and IGNORED_PART not in f.parts)
    return [path] if path.is_file() else []


def digest(root: Path, paths: tuple[str, ...]) -> str:
    rows = {
        f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
        for entry in paths
        for f in _files(root, entry)
    }
    text = "\n".join(f"{p}\t{h}" for p, h in sorted(rows.items()))
    return hashlib.sha256(text.encode()).hexdigest()
