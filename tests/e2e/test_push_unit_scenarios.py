import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from tests.integration.test_repo_git import commit, git
from tests.support.push_repo import APPROVED, CHANGED, README, merge, published

pytestmark = pytest.mark.requirement("REQ-2026-020-F01")


def push_hook(repo: Path) -> tuple[int, str]:
    payload = {"tool_name": "Bash", "tool_input": {"command": "git push"}, "cwd": str(repo)}
    result = CliRunner().invoke(main, ["hook", "pre-tool-use"], input=json.dumps(payload))
    return result.exit_code, result.stderr


@pytest.mark.spec("L1-E01")
def test_merges_that_pass_one_by_one_can_be_pushed_together(tmp_path: Path) -> None:
    repo = published(tmp_path)
    merge(repo, APPROVED)
    merge(repo, {**APPROVED, **CHANGED})
    assert push_hook(repo)[0] == 0


@pytest.mark.spec("L1-E02")
def test_the_merge_that_breaks_a_rule_is_named(tmp_path: Path) -> None:
    repo = published(tmp_path)
    first = merge(repo, {**README, "docs/a.md": b"a"})
    second = merge(repo, {**README, "docs/a.md": b"a", **CHANGED})
    code, err = push_hook(repo)
    assert code == 2
    assert "K.a" in err
    assert second in err
    assert first not in err


@pytest.mark.spec("L1-E03")
def test_another_branch_is_still_judged_as_a_whole(tmp_path: Path) -> None:
    repo = published(tmp_path)
    git(repo, "switch", "-q", "-c", "work")
    commit(repo, APPROVED)
    commit(repo, {**APPROVED, **CHANGED})
    code, err = push_hook(repo)
    assert code == 2
    assert "K.a" in err
