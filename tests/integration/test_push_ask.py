import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters import global_hook
from jtc_gov.adapters.cli import main
from jtc_gov.adapters.global_hook import PUSH_ASK, decide_command_text, push_ask
from tests.integration.test_repo_git import commit, git
from tests.support.fake_repo import with_approval
from tests.support.guard_repos import bash

REQ = "REQ-2026-099"
SPEC = f"- **[{REQ}-F01] x**\n"
SCRIPT = "/home/u/.claude/bin/merge-to-main.sh"


@pytest.fixture
def repo_dir(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, {"README.md": b"x"})
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return tmp_path


def _guard(repo_dir: Path, command: str) -> str:
    result = CliRunner().invoke(main, ["hook", "global-guard"], input=bash(repo_dir, command))
    return result.stdout


@pytest.mark.requirement("REQ-2026-016-F02")
@pytest.mark.spec("L3-U06", "L2-I04", "L1-E04")
def test_push_ask_states_the_facts_when_src_changes(repo_dir: Path) -> None:
    files = {"README.md": b"x", "src/a.py": b"x", **with_approval(REQ, "open", SPEC)}
    commit(repo_dir, files)
    commit(repo_dir, {**files, "src/b.py": b"y"})
    text = push_ask(str(repo_dir))
    assert "未 push 2 件" in text
    assert f"{REQ} 新規 open" in text
    assert "approval.json の変更: あり" in text
    assert "\n" not in text


@pytest.mark.requirement("REQ-2026-016-F02")
@pytest.mark.spec("L3-U06", "L2-I04")
def test_push_ask_says_no_when_only_documents_change(repo_dir: Path) -> None:
    commit(repo_dir, {"docs/a.md": b"y"})
    text = push_ask(str(repo_dir))
    assert "未 push 1 件" in text
    assert "変更: なし" in text


@pytest.mark.requirement("REQ-2026-016-F02")
@pytest.mark.spec("L3-U07", "L2-I04", "L1-E05")
def test_push_ask_falls_back_without_a_repository_or_a_remote_main(
    repo_dir: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    assert push_ask(str(tmp_path_factory.mktemp("not-a-repo"))) == PUSH_ASK
    git(repo_dir, "update-ref", "-d", "refs/remotes/origin/main")
    assert push_ask(str(repo_dir)) == PUSH_ASK


@pytest.mark.requirement("REQ-2026-016-F02")
@pytest.mark.spec("L3-U08", "L2-I05", "L1-E03")
def test_the_merge_script_asks_nothing(repo_dir: Path) -> None:
    assert _guard(repo_dir, f"{SCRIPT} feat/x /tmp/msg.md") == ""
    assert decide_command_text(f"{SCRIPT} feat/x m.md").kind == "allow"


@pytest.mark.requirement("REQ-2026-016-F02")
@pytest.mark.spec("L3-U08", "L2-I05", "L1-E04")
def test_a_push_asks_once_with_the_facts(repo_dir: Path) -> None:
    commit(repo_dir, {"src/a.py": b"x"})
    output = json.loads(_guard(repo_dir, "git push origin main"))["hookSpecificOutput"]
    assert output["permissionDecision"] == "ask"
    assert "未 push 1 件" in output["permissionDecisionReason"]


@pytest.mark.requirement("REQ-2026-016-F02")
@pytest.mark.spec("L2-I05")
def test_other_commands_keep_their_decisions(repo_dir: Path) -> None:
    assert _guard(repo_dir, "git status") == ""


@pytest.mark.requirement("REQ-2026-016-F02")
@pytest.mark.spec("L3-U09")
@pytest.mark.parametrize("name", ["merge_ask", "MERGE_ASK", "MERGE_SCRIPT_ASK", "MERGE_SCRIPT"])
def test_the_old_merge_confirmation_is_gone(name: str) -> None:
    assert not hasattr(global_hook, name)
