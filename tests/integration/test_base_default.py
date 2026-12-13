from pathlib import Path

import pytest

from jtc_gov.adapters.repo_git import DEFAULT_BASE, WORKTREE, GitRepo
from tests.integration.test_repo_git import commit, git

GATE_SCRIPT = Path(__file__).parents[2] / "scripts" / "gate.sh"


@pytest.mark.requirement("REQ-2026-018-F01")
@pytest.mark.spec("L2-I01")
def test_the_default_base_sees_only_the_branch_changes(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, {"a.txt": b"1"})
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    commit(tmp_path, {"a.txt": b"1", "merged.txt": b"2"})
    git(tmp_path, "checkout", "-q", "-b", "feat/x")
    (tmp_path / "mine.txt").write_bytes(b"3")
    repo = GitRepo(tmp_path, DEFAULT_BASE, WORKTREE)
    assert [c.new_path for c in repo.changes()] == ["mine.txt"]


@pytest.mark.requirement("REQ-2026-018-F01")
@pytest.mark.spec("L2-I02")
def test_the_gate_script_defaults_to_main_and_keeps_the_override() -> None:
    assert 'BASE="${GATE_BASE:-main}"' in GATE_SCRIPT.read_text(encoding="utf-8")
