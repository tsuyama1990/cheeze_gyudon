from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from tests.integration.test_repo_git import commit, git
from tests.support.fake_repo import with_approval

REQ = "REQ-2026-010"
README = {"README.md": b"r"}
TEST_FILE = (
    b'import pytest\n\n\n@pytest.mark.requirement("REQ-2026-010-F01")\n'
    b"def test_a() -> None:\n    pass\n"
)
CHANGED = {"src/a.py": b"x = 1\n", "tests/test_a.py": TEST_FILE}


@pytest.fixture
def stale_origin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """main holds an approval that origin/main does not know yet; a branch changes src."""
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, README)
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    commit(tmp_path, {**README, **with_approval(REQ)})
    git(tmp_path, "checkout", "-q", "-b", "feat/x")
    for path, data in CHANGED.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(data)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.requirement("REQ-2026-018-F01")
@pytest.mark.spec("L1-E01")
def test_a_stale_origin_main_does_not_stop_work_on_a_branch(stale_origin: Path) -> None:
    result = CliRunner().invoke(main, ["check"])
    assert "K.a" not in result.output


@pytest.mark.requirement("REQ-2026-018-F01")
@pytest.mark.spec("L1-E02")
def test_an_explicit_origin_main_base_still_compares_against_it(stale_origin: Path) -> None:
    result = CliRunner().invoke(main, ["check", "--base", "origin/main"])
    assert (result.exit_code, "K.a" in result.output) == (1, True)
