import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from jtc_gov.domain.gates import DELIVERABLES
from tests.integration.test_repo_git import commit, root  # noqa: F401
from tests.support.fake_repo import design_files, with_approval
from tests.support.step_notes import passing_notes

REQ = "REQ-2026-099"
SPEC = f"- **[{REQ}-F01] x**\n"
APPROVAL = f".specs/{REQ}/approval.json"
MINUS = "\N{MINUS SIGN}"


def _run(repo_dir: Path, monkeypatch: pytest.MonkeyPatch, *args: str) -> tuple[int, str]:
    monkeypatch.chdir(repo_dir)
    result = CliRunner().invoke(main, list(args))
    return result.exit_code, result.output


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L2-I07", "L1-E04")
def test_changes_shows_the_branch_changes(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    base = commit(root, {"README.md": b"x", **with_approval(REQ, "open", SPEC)})
    changed = with_approval(REQ, "open", SPEC + "- **[REQ-2026-099-F02] y**\n")
    commit(
        root,
        {"README.md": b"x", **changed, f".specs/{REQ}/decisions.md": b"| DEC-001 | why | x |\n"},
    )
    code, out = _run(root, monkeypatch, "changes", REQ, "--base", base, "--head", "HEAD")
    assert code == 0
    assert out.splitlines()[0] == "承認: open→open(ハッシュ更新)"
    assert f"01_req_spec.md 変更 +1 {MINUS}0" in out
    assert "決定: DEC-001 why" in out
    assert len(out.splitlines()) <= 20


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L2-I07")
def test_changes_rejects_an_unknown_requirement_and_a_bad_ref(
    root: Path,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = commit(root, {"README.md": b"x"})
    code, out = _run(root, monkeypatch, "changes", REQ, "--base", base)
    assert code == 2
    assert REQ in out
    assert _run(root, monkeypatch, "changes", REQ, "--base", "no-such-ref")[0] == 2


@pytest.mark.requirement("REQ-2026-015-F04")
@pytest.mark.spec("L2-I08", "L2-I09", "L1-E06", "L3-U14")
def test_approve_open_writes_the_approval_in_the_existing_format(
    root: Path,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = commit(root, {"README.md": b"x", **design_files(REQ, SPEC), **passing_notes(REQ)})
    code, out = _run(root, monkeypatch, "approve", REQ, "--state", "open", "--base", base)
    assert code == 0
    assert "承認: 新規 open" in out
    text = (root / APPROVAL).read_text(encoding="utf-8")
    assert text.endswith("}\n")
    assert list(json.loads(text)) == ["requirement", "state", "files"]
    assert len(json.loads(text)["files"]) == len(DELIVERABLES) * 2
    check = _run(root, monkeypatch, "check", "--base", base)
    assert check[0] == 0, check[1]


@pytest.mark.requirement("REQ-2026-015-F04")
@pytest.mark.spec("L2-I08", "L1-E07", "L3-U15")
def test_approve_open_refuses_missing_documents(
    root: Path,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    files = design_files(REQ, SPEC)
    del files[f".specs/{REQ}/04_unit_tests.md"]
    base = commit(root, {"README.md": b"x", **files})
    code, out = _run(root, monkeypatch, "approve", REQ, "--state", "open", "--base", base)
    assert code == 2
    assert "04_unit_tests.md" in out
    assert not (root / APPROVAL).exists()


@pytest.mark.requirement("REQ-2026-015-F04")
@pytest.mark.spec("L2-I08")
@pytest.mark.parametrize("state", ["closed", "withdrawn"])
def test_approve_closed_and_withdrawn_need_no_complete_set(
    root: Path,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
    state: str,
) -> None:
    base = commit(root, {"README.md": b"x", f".specs/{REQ}/01_req_spec.md": SPEC.encode()})
    code, _ = _run(root, monkeypatch, "approve", REQ, "--state", state, "--base", base)
    assert code == 0
    assert json.loads((root / APPROVAL).read_text(encoding="utf-8"))["state"] == state


@pytest.mark.requirement("REQ-2026-015-F04")
@pytest.mark.spec("L2-I08", "L3-U15")
def test_approve_unknown_requirement_and_bad_state(
    root: Path,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = commit(root, {"README.md": b"x"})
    code, out = _run(root, monkeypatch, "approve", REQ, "--state", "open", "--base", base)
    assert code == 2
    assert REQ in out
    assert _run(root, monkeypatch, "approve", REQ, "--state", "bogus", "--base", base)[0] == 2
    assert not (root / APPROVAL).exists()
