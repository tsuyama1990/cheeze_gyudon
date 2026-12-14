import os
import subprocess
from collections.abc import Sequence
from pathlib import Path

from jtc_gov.domain.errors import RepoError
from jtc_gov.domain.models import Change, Ref, Status

WORKTREE = "worktree"
DEFAULT_BASE = "main"
PUSH_BASE = "origin/main"
_GITLINK_MODE = b"160000"
_STATUS: dict[str, Status] = {"A": "added", "M": "modified", "T": "modified", "D": "deleted"}


class GitRepo:
    def __init__(self, root: Path, base: str, head: str) -> None:
        self._root = root
        self._rev: dict[Ref, str] = {"base": base, "head": head}
        for rev in (base, head):
            if rev != WORKTREE:
                self._git("rev-parse", "--verify", f"{rev}^{{commit}}")
        tip = "HEAD" if head == WORKTREE else head
        self._fork_point = self._git("merge-base", base, tip).decode().strip()

    def _run(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        cmd = ["git", "-C", str(self._root), "-c", "core.quotepath=off", *args]
        try:
            return subprocess.run(cmd, capture_output=True, check=False)  # noqa: S603
        except OSError as e:
            raise RepoError(str(e)) from e

    def _git(self, *args: str) -> bytes:
        done = self._run(*args)
        if done.returncode != 0:
            raise RepoError(done.stderr.decode(errors="replace").strip())
        return done.stdout

    def _names(self, *args: str) -> list[str]:
        try:
            names = [n.decode() for n in self._git(*args).split(b"\0") if n]
        except UnicodeDecodeError as e:
            msg = f"path is not valid UTF-8: {e}"
            raise RepoError(msg) from e
        nested = [n for n in names if n.endswith("/")]
        if nested:
            msg = f"nested repository is not supported: {nested[0]}"
            raise RepoError(msg)
        return names

    def read(self, path: str, ref: Ref) -> bytes | None:
        rev = self._rev[ref]
        if rev == WORKTREE:
            return self._read_worktree(path)
        entry = self._git("ls-tree", rev, "--", path).split()
        if not entry:
            return None
        if entry[0] == _GITLINK_MODE:
            msg = f"submodule is not supported: {path}"
            raise RepoError(msg)
        return self._git("show", f"{rev}:{path}")

    def _read_worktree(self, path: str) -> bytes | None:
        if path not in self.list("head"):
            return None
        full = self._root / path
        if full.is_symlink():
            return os.fsencode(full.readlink())
        if full.is_dir():
            msg = f"submodule is not supported: {path}"
            raise RepoError(msg)
        return full.read_bytes()

    def list(self, ref: Ref) -> Sequence[str]:
        rev = self._rev[ref]
        if rev != WORKTREE:
            return sorted(self._names("ls-tree", "-r", "--name-only", "-z", rev))
        present = self._names("ls-files", "-z", "-c", "-o", "--exclude-standard")
        deleted = set(self._names("ls-files", "-z", "-d"))
        return sorted(set(present) - deleted)

    def since(self, path: str) -> "GitRepo":
        args = ("log", "--first-parent", "-1", "--format=%H", self._rev["base"], "--", path)
        start = self._git(*args).decode().strip()
        return GitRepo(self._root, start, self._rev["head"]) if start else self

    def changes(self) -> Sequence[Change]:
        head = self._rev["head"]
        revs = (self._fork_point,) if head == WORKTREE else (self._fork_point, head)
        tokens = self._names("diff", "-M", "--name-status", "-z", *revs)
        out: list[Change] = []
        i = 0
        while i < len(tokens):
            code = tokens[i][0]
            if code == "R":
                out.append(Change(tokens[i + 1], tokens[i + 2], "renamed"))
                i += 3
            elif code in _STATUS:
                path = tokens[i + 1]
                status = _STATUS[code]
                out.append(
                    Change(
                        None if status == "added" else path,
                        None if status == "deleted" else path,
                        status,
                    )
                )
                i += 2
            else:
                msg = f"unsupported status: {tokens[i]}"
                raise RepoError(msg)
        if head == WORKTREE:
            untracked = self._names("ls-files", "-z", "-o", "--exclude-standard")
            out += [Change(None, p, "added") for p in untracked]
        return out


def push_units(root: Path) -> list[tuple[str, GitRepo]]:
    """On the main branch, each unpushed first-parent commit as its own change; else nothing."""

    def lines(*args: str) -> list[str]:
        cmd = ["git", "-C", str(root), *args]
        done = subprocess.run(cmd, capture_output=True, check=False)  # noqa: S603
        return done.stdout.decode().split() if done.returncode == 0 else []

    if lines("symbolic-ref", "--short", "HEAD") != [DEFAULT_BASE]:
        return []
    revs = ("--first-parent", "--reverse", "--abbrev-commit", f"{PUSH_BASE}..HEAD")
    return [(c, GitRepo(root, f"{c}^1", c)) for c in lines("rev-list", *revs)]


def find_root(cwd: Path) -> Path:
    try:
        done = subprocess.run(  # noqa: S603
            ["git", "-C", str(cwd), "rev-parse", "--show-toplevel"],  # noqa: S607
            capture_output=True,
            check=False,
        )
    except OSError as e:
        raise RepoError(str(e)) from e
    if done.returncode != 0:
        raise RepoError(done.stderr.decode(errors="replace").strip())
    return Path(done.stdout.decode().strip())
