"""A work repo with an origin/main, and merge commits built on top of it."""

from collections.abc import Mapping
from pathlib import Path

from tests.integration.test_repo_git import commit, git
from tests.support.fake_repo import with_approval

REQ = "REQ-2026-010"
README = {"README.md": b"r"}
APPROVED = {**README, **with_approval(REQ)}
TEST_FILE = (
    b'import pytest\n\n\n@pytest.mark.requirement("REQ-2026-010-F01")\n'
    b"def test_a() -> None:\n    pass\n"
)
CHANGED = {"src/a.py": b"x = 1\n", "tests/test_a.py": TEST_FILE}


def published(tmp_path: Path) -> Path:
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    work.mkdir()
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    git(work, "init", "-q", "-b", "main")
    git(work, "remote", "add", "origin", str(remote))
    commit(work, README)
    git(work, "push", "-q", "origin", "main")
    git(work, "fetch", "-q", "origin")
    return work


def merge(repo: Path, files: Mapping[str, bytes]) -> str:
    """Merge a one-commit branch holding exactly `files`; return the merge commit id."""
    git(repo, "switch", "-q", "-c", "topic")
    commit(repo, files)
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "m", "topic")
    git(repo, "branch", "-q", "-D", "topic")
    return git(repo, "rev-parse", "--short", "HEAD")
