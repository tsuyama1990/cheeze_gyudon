import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from jtc_gov.adapters.global_hook import MERGE_SCRIPT_ASK, merge_ask
from tests.integration.test_repo_git import commit, git
from tests.support.fake_repo import with_approval
from tests.support.guard_repos import bash

REQ = "REQ-2026-099"
SPEC = f"- **[{REQ}-F01] x**\n"


@pytest.fixture
def repo_dir(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    return tmp_path


MINUS = "\N{MINUS SIGN}"
SCRIPT = "/home/u/.claude/bin/merge-to-main.sh"


def _branch_with_a_renewed_approval(repo_dir: Path) -> None:
    commit(repo_dir, {"README.md": b"x", **with_approval(REQ, "open", SPEC)})
    git(repo_dir, "checkout", "-q", "-b", "feat/x")
    commit(
        repo_dir,
        {"README.md": b"x", **with_approval(REQ, "open", SPEC + "- **[REQ-2026-099-F02] y**\n")},
    )
    git(repo_dir, "checkout", "-q", "main")


@pytest.mark.requirement("REQ-2026-015-F05")
@pytest.mark.spec("L3-U16", "L3-U17", "L2-I10")
def test_merge_ask_states_the_facts_in_one_short_line(repo_dir: Path) -> None:
    _branch_with_a_renewed_approval(repo_dir)
    text = merge_ask(f"{SCRIPT} feat/x /tmp/msg.md", str(repo_dir))
    assert "\n" not in text
    assert len(text) <= 150
    assert text.startswith("feat/x を main へ")
    assert f"+1 {MINUS}0" in text
    assert f"{REQ} open→open(ハッシュ更新)" in text
    assert "push 前なら戻せます" in text
    assert f"gov changes {REQ}" in text


@pytest.mark.requirement("REQ-2026-015-F05")
@pytest.mark.spec("L3-U16", "L2-I10")
def test_merge_ask_falls_back_to_the_fixed_text(
    repo_dir: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    _branch_with_a_renewed_approval(repo_dir)
    assert merge_ask(f"{SCRIPT} no-such-branch /tmp/msg.md", str(repo_dir)) == MERGE_SCRIPT_ASK
    outside = tmp_path_factory.mktemp("not-a-repo")
    assert merge_ask(f"{SCRIPT} feat/x /tmp/msg.md", str(outside)) == MERGE_SCRIPT_ASK
    git(repo_dir, "checkout", "-q", "-b", "feat/plain")
    commit(repo_dir, {"README.md": b"changed", **with_approval(REQ, "open", SPEC)})
    git(repo_dir, "checkout", "-q", "main")
    assert merge_ask(f"{SCRIPT} feat/plain /tmp/msg.md", str(repo_dir)) == MERGE_SCRIPT_ASK


@pytest.mark.requirement("REQ-2026-015-F05")
@pytest.mark.spec("L2-I11", "L1-E08")
def test_the_global_guard_asks_with_the_facts_for_the_merge_script(repo_dir: Path) -> None:
    _branch_with_a_renewed_approval(repo_dir)
    result = CliRunner().invoke(
        main, ["hook", "global-guard"], input=bash(repo_dir, f"{SCRIPT} feat/x /tmp/msg.md")
    )
    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["permissionDecision"] == "ask"
    assert f"{REQ} open→open(ハッシュ更新)" in output["permissionDecisionReason"]


@pytest.mark.requirement("REQ-2026-015-F05")
@pytest.mark.spec("L2-I11", "L1-E09")
def test_the_global_guard_keeps_the_fixed_text_without_requirements(repo_dir: Path) -> None:
    commit(repo_dir, {"README.md": b"x"})
    git(repo_dir, "checkout", "-q", "-b", "feat/x")
    commit(repo_dir, {"README.md": b"y"})
    git(repo_dir, "checkout", "-q", "main")
    result = CliRunner().invoke(
        main, ["hook", "global-guard"], input=bash(repo_dir, f"{SCRIPT} feat/x /tmp/msg.md")
    )
    assert (
        json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
        == MERGE_SCRIPT_ASK
    )


@pytest.mark.requirement("REQ-2026-015-F04")
@pytest.mark.spec("L1-E10")
def test_the_global_guard_asks_before_gov_approve(repo_dir: Path) -> None:
    commit(repo_dir, {"README.md": b"x"})
    result = CliRunner().invoke(
        main, ["hook", "global-guard"], input=bash(repo_dir, f"gov approve {REQ} --state open")
    )
    reason = json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
    assert REQ in reason
