import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from jtc_gov.checks.d import check_d
from jtc_gov.derive.steps import first_unmet
from jtc_gov.domain.steps import load, parse
from tests.integration.test_repo_git import commit, git
from tests.support.fake_repo import FakeRepo, with_approval
from tests.support.guard_repos import bash
from tests.support.step_notes import note, passing_notes

REQ = "REQ-2026-099"
OLD = "REQ-2026-018"
CFG = load()
ALL = len(CFG.steps)
CHOICE = f".specs/{REQ}/work/02_choice.md"
PROBLEM = f".specs/{REQ}/work/00_problem.md"
OPTIONS = f".specs/{REQ}/work/01_options.md"
DESIGN = f".specs/{REQ}/02_system_design.md"


def _rules(base: dict[str, bytes], head: dict[str, bytes]) -> list[str]:
    repo = FakeRepo(base, head)
    return [f.rule for f in check_d(repo, repo.changes())]


def _hook(root: Path, target: str) -> tuple[int, str]:
    payload = {"tool_name": "Write", "tool_input": {"file_path": target}, "cwd": str(root)}
    result = CliRunner().invoke(main, ["hook", "pre-tool-use"], input=json.dumps(payload))
    return result.exit_code, result.stderr


def _repo(root: Path, files: dict[str, bytes]) -> Path:
    git(root, "init", "-q", "-b", "main")
    commit(root, {"README.md": b"x", **files})
    return root


@pytest.mark.requirement("REQ-2026-019-F02")
@pytest.mark.spec("L2-I01")
def test_the_packaged_definition_is_typed() -> None:
    assert (ALL, CFG.since) == (4, "REQ-2026-019")
    with pytest.raises(ValueError, match="since"):
        parse(
            'since = 3\nsection = "s"\nunknown = "u"\n[[steps]]\nname="a"\nfile="f"\n'
            'items=[{id="A",text="t"}]'
        )


@pytest.mark.requirement("REQ-2026-019-F01")
@pytest.mark.spec("L2-I02")
def test_the_global_guard_asks_about_push_only(tmp_path: Path) -> None:
    root = _repo(tmp_path, {})
    git(root, "checkout", "-q", "-b", "feat/x")
    approval = f".specs/{REQ}/approval.json"
    commands = [f"echo x > {approval}", f"gov approve {REQ} --state open", "git push"]
    outputs = [
        CliRunner().invoke(main, ["hook", "global-guard"], input=bash(root, c)).stdout
        for c in commands
    ]
    assert [('"ask"' in out) for out in outputs] == [False, False, True]


@pytest.mark.requirement("REQ-2026-019-F01")
@pytest.mark.spec("L2-I03")
def test_an_approval_change_needs_a_quoted_decision() -> None:
    head = {**with_approval(REQ), **passing_notes(REQ)}
    unquoted = {**head, f".specs/{REQ}/decisions.md": b"| DEC-1 | ok |"}
    assert "D.e" in _rules({}, unquoted)
    assert "D.e" not in _rules({}, head)
    assert "D.e" not in _rules(unquoted, unquoted)


@pytest.mark.requirement("REQ-2026-019-F03")
@pytest.mark.spec("L2-I04")
def test_the_first_unmet_step_is_reported() -> None:
    def unmet(files: dict[str, bytes]) -> tuple[str, str] | None:
        found = first_unmet(FakeRepo({}, files), "head", REQ, CFG, ALL)
        return (found[0].name, found[1][0]) if found else None

    full = passing_notes(REQ)
    assert unmet(full) is None
    assert unmet(passing_notes(REQ, 3)) == (
        "impact",
        f"成果物が無い: .specs/{REQ}/work/03_impact.md",
    )
    ng = note(CFG.steps[2], status="ng").encode()
    assert unmet({**full, CHOICE: ng}) == ("choice", "項目 C1 が ng")
    bad = note(CFG.steps[1], "file:none").encode()
    assert unmet({**full, OPTIONS: bad}) == ("options", "項目 O1 の根拠が無効")


@pytest.mark.requirement("REQ-2026-019-F04")
@pytest.mark.spec("L2-I05")
def test_a_design_write_waits_for_every_step(tmp_path: Path) -> None:
    root = _repo(tmp_path, passing_notes(REQ, 3))
    assert _hook(root, DESIGN)[0] == 2
    assert _hook(root, f".specs/{OLD}/02_system_design.md")[0] == 0
    assert _hook(root, f".specs/{REQ}/brief.md")[0] == 0
    for path, content in passing_notes(REQ).items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(content)
    assert _hook(root, DESIGN)[0] == 0


@pytest.mark.requirement("REQ-2026-019-F04")
@pytest.mark.spec("L2-I06")
def test_a_later_step_waits_for_the_first_one(tmp_path: Path) -> None:
    root = _repo(tmp_path, {f".specs/{REQ}/brief.md": b"x"})
    code, reason = _hook(root, CHOICE)
    assert code == 2
    assert "ステップ problem が未完了" in reason
    assert PROBLEM in reason


@pytest.mark.requirement("REQ-2026-019-F05")
@pytest.mark.spec("L2-I07")
def test_opening_needs_every_step_and_no_review_verdict() -> None:
    approved = with_approval(REQ)
    assert "D.f" not in _rules({}, {**approved, **passing_notes(REQ)})
    assert "D.f" in _rules({}, {**approved, **passing_notes(REQ, 2)})
    failed_review = {f".specs/{REQ}/review.md": b"## Verdict\nFAIL\n"}
    assert "D.f" not in _rules({}, {**approved, **passing_notes(REQ), **failed_review})


@pytest.mark.requirement("REQ-2026-019-F05")
@pytest.mark.spec("L2-I08")
def test_closing_needs_every_step() -> None:
    base = {**with_approval(REQ), **passing_notes(REQ)}
    closed = with_approval(REQ, "closed")
    assert "D.f" not in _rules(base, {**closed, **passing_notes(REQ)})
    assert "D.f" in _rules(base, {**closed, **passing_notes(REQ, 1)})


@pytest.mark.requirement("REQ-2026-019-F05")
@pytest.mark.spec("L2-I09")
def test_an_older_requirement_needs_no_steps() -> None:
    rules = _rules({}, with_approval(OLD))
    assert "D.f" not in rules
