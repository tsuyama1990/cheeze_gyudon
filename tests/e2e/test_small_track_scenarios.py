import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from tests.integration.test_repo_git import commit, git
from tests.support import small_repo as small

README = {"README.md": b"r", "src/a.py": b""}


def write(root: Path, files: dict[str, bytes]) -> None:
    for path, data in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(data)


def gov(*args: str) -> tuple[int, str]:
    result = CliRunner().invoke(main, list(args))
    return result.exit_code, result.stdout + result.stderr


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, README)
    git(tmp_path, "switch", "-q", "-c", "work")
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.requirement("REQ-2026-021-F01")
@pytest.mark.spec("L1-E01")
def test_two_documents_and_two_notes_are_enough(root: Path) -> None:
    write(root, {**small.documents(), **small.notes()})
    assert gov("approve", small.REQ, "--state", "open")[0] == 0
    assert gov("check", "--base", "main")[0] == 0
    (root / f".specs/{small.REQ}/approval.json").unlink()
    write(root, small.documents(small.PLAIN_SPEC))
    code, out = gov("approve", small.REQ, "--state", "open")
    assert code != 0
    assert "02_system_design.md" in out


@pytest.mark.requirement("REQ-2026-021-F03")
@pytest.mark.spec("L1-E02")
@pytest.mark.parametrize(("second", "rejected"), [(20, False), (21, True)])
def test_the_limit_counts_everything_added_since_the_approval(
    root: Path, second: int, *, rejected: bool
) -> None:
    git(root, "switch", "-q", "main")
    start = {**README, **small.approved()}
    commit(root, start)
    first = {**start, "src/a.py": small.code(30), "tests/test_a.py": small.test_file("a")}
    commit(root, first)
    git(root, "switch", "-q", "-c", "more")
    commit(
        root,
        {
            **first,
            "src/a.py": small.code(30 + second),
            "tests/test_b.py": small.test_file("b"),
        },
    )
    code, out = gov("check", "--base", "main")
    assert ("K.d" in out) is rejected
    assert (code != 0) is rejected


@pytest.mark.requirement("REQ-2026-021-F02")
@pytest.mark.spec("L1-E03")
def test_the_hook_asks_a_small_requirement_for_two_notes(root: Path) -> None:
    write(root, small.notes(impact=False))
    for target in (small.IMPACT, f".specs/{small.REQ}/01_req_spec.md"):
        payload = {"tool_name": "Write", "tool_input": {"file_path": target}, "cwd": str(root)}
        result = CliRunner().invoke(main, ["hook", "pre-tool-use"], input=json.dumps(payload))
        assert result.exit_code == 0, result.stderr
        write(root, small.notes())
