import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from jtc_gov.derive.steps import note_problems
from jtc_gov.domain.steps import load
from tests.integration.test_repo_git import commit, git
from tests.support.fake_repo import FakeRepo, with_approval
from tests.support.guard_repos import bash, write
from tests.support.step_notes import note, passing_notes

REQ = "REQ-2026-099"
OLD = "REQ-2026-018"
APPROVAL = f".specs/{REQ}/approval.json"
DESIGN = f".specs/{REQ}/02_system_design.md"
CFG = load()


def _invoke(*args: str, payload: str | None = None) -> tuple[int, str, str]:
    result = CliRunner().invoke(main, list(args), input=payload)
    return result.exit_code, result.stdout, result.stderr


def _branch(root: Path, files: dict[str, bytes]) -> Path:
    git(root, "init", "-q", "-b", "main")
    commit(root, {"README.md": b"x"})
    git(root, "checkout", "-q", "-b", "feat/x")
    commit(root, {"README.md": b"x", **files})
    return root


def _check(root: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.chdir(root)
    return _invoke("check", "--base", "main")[1]


def _write_design(root: Path, path: str = DESIGN) -> tuple[int, str]:
    payload = {"tool_name": "Write", "tool_input": {"file_path": path}, "cwd": str(root)}
    code, _, err = _invoke("hook", "pre-tool-use", payload=json.dumps(payload))
    return code, err


@pytest.mark.requirement("REQ-2026-019-F01")
@pytest.mark.spec("L1-E01")
def test_approval_acts_run_without_a_confirmation(tmp_path: Path) -> None:
    root = _branch(tmp_path, {})
    payloads = [
        bash(root, f"echo x > {APPROVAL}"),
        write(root, APPROVAL),
        bash(root, f"gov approve {REQ} --state open"),
        bash(root, "git push"),
    ]
    outputs = [_invoke("hook", "global-guard", payload=p)[1] for p in payloads]
    assert ['"ask"' in out for out in outputs] == [False, False, False, True]


@pytest.mark.requirement("REQ-2026-019-F01")
@pytest.mark.spec("L1-E02")
def test_an_unquoted_approval_is_found_afterwards(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {**with_approval(REQ), **passing_notes(REQ), f".specs/{REQ}/decisions.md": b"ok"}
    assert "D.e" in _check(_branch(tmp_path, files), monkeypatch)


@pytest.mark.requirement("REQ-2026-019-F01")
@pytest.mark.spec("L1-E03")
def test_a_quoted_approval_is_accepted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _branch(tmp_path, {**with_approval(REQ), **passing_notes(REQ)})
    assert "D.e" not in _check(root, monkeypatch)


@pytest.mark.requirement("REQ-2026-019-F02", "REQ-2026-019-F03")
@pytest.mark.spec("L1-E04")
def test_notes_pass_or_fail_with_item_ids() -> None:
    step, repo = CFG.steps[0], FakeRepo({}, {})

    def problems(text: str) -> list[str]:
        return note_problems(repo, "head", text, step, CFG)

    assert problems(note(step)) == []
    assert problems(note(step, status="ng"))[0] == "項目 P1 が ng"
    assert problems(note(step, "file:none"))[0] == "項目 P1 の根拠が無効"
    assert problems(note(step).replace("P4 対象外を書いた", "P4 x")) == ["項目 P4 が無い"]


@pytest.mark.requirement("REQ-2026-019-F04")
@pytest.mark.spec("L1-E05")
def test_a_design_write_is_refused_while_a_step_is_missing(tmp_path: Path) -> None:
    code, reason = _write_design(_branch(tmp_path, passing_notes(REQ, 3)))
    assert code == 2
    assert "ステップ impact" in reason
    assert f".specs/{REQ}/work/03_impact.md" in reason


@pytest.mark.requirement("REQ-2026-019-F04")
@pytest.mark.spec("L1-E06")
def test_a_design_write_passes_when_every_step_passes(tmp_path: Path) -> None:
    assert _write_design(_branch(tmp_path, passing_notes(REQ)))[0] == 0


@pytest.mark.requirement("REQ-2026-019-F04")
@pytest.mark.spec("L1-E07")
def test_older_requirements_are_not_checked(tmp_path: Path) -> None:
    root = _branch(tmp_path, {})
    assert _write_design(root, f".specs/{OLD}/02_system_design.md")[0] == 0


@pytest.mark.requirement("REQ-2026-019-F05")
@pytest.mark.spec("L1-E08")
def test_an_open_approval_without_a_step_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _branch(tmp_path, {**with_approval(REQ), **passing_notes(REQ, 2)})
    output = _check(root, monkeypatch)
    assert "D.f" in output
    assert "ステップ choice" in output
