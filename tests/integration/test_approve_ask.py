import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from tests.integration.test_repo_git import commit, git
from tests.support.guard_repos import bash

REQ = "REQ-2026-099"


@pytest.fixture
def repo_dir(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    return tmp_path


@pytest.mark.requirement("REQ-2026-015-F04")
@pytest.mark.spec("L1-E10")
def test_the_global_guard_asks_before_gov_approve(repo_dir: Path) -> None:
    commit(repo_dir, {"README.md": b"x"})
    result = CliRunner().invoke(
        main, ["hook", "global-guard"], input=bash(repo_dir, f"gov approve {REQ} --state open")
    )
    reason = json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
    assert REQ in reason
