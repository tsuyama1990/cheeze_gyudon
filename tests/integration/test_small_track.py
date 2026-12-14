import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from jtc_gov.adapters.repo_git import GitRepo
from jtc_gov.checks.d import check_d
from jtc_gov.checks.k import check_k
from jtc_gov.derive.gates import display_gate
from jtc_gov.derive.progress import DONE, steps
from tests.integration.test_repo_git import commit, git
from tests.support import small_repo as small
from tests.support.fake_repo import FakeRepo

A, B = "src/a.py", "src/b.py"


def d_rules(head: dict[str, bytes]) -> list[str]:
    repo = FakeRepo({}, head)
    return [f.rule for f in check_d(repo, repo.changes())]


def k_rules(
    before: dict[str, bytes],
    after: dict[str, bytes],
    spec: str = small.SPEC,
    renames: dict[str, str] | None = None,
) -> list[str]:
    base = {**small.approved(spec), **before}
    head = {**small.approved(spec), **after, "tests/test_a.py": small.test_file("a")}
    repo = FakeRepo(base, head, renames)
    return [f.rule for f in check_k(repo, repo.changes())]


@pytest.mark.requirement("REQ-2026-021-F01")
@pytest.mark.spec("L2-I01")
def test_only_a_declared_requirement_may_open_with_two_documents() -> None:
    assert d_rules(small.approved()) == []
    assert "D.a" in d_rules(small.approved(small.PLAIN_SPEC))


@pytest.mark.requirement("REQ-2026-021-F01")
@pytest.mark.spec("L2-I02")
def test_progress_counts_the_design_as_complete() -> None:
    repo = FakeRepo({}, small.approved())
    assert steps(repo, "head", small.REQ)[0].mark == DONE
    assert display_gate(repo, "head", small.REQ) == 5


@pytest.mark.requirement("REQ-2026-021-F02")
@pytest.mark.spec("L2-I03")
def test_approval_asks_a_small_requirement_for_two_notes() -> None:
    assert "D.f" not in d_rules(small.approved())
    without = {k: v for k, v in small.approved().items() if k != small.IMPACT}
    assert "D.f" in d_rules(without)


@pytest.mark.requirement("REQ-2026-021-F02")
@pytest.mark.spec("L2-I04")
@pytest.mark.parametrize(("declared", "code"), [(True, 0), (False, 2)])
def test_the_hook_order_follows_the_problem_note(
    tmp_path: Path, code: int, *, declared: bool
) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, small.notes(impact=False, declared=declared))
    payload = {
        "tool_name": "Write",
        "tool_input": {"file_path": small.IMPACT},
        "cwd": str(tmp_path),
    }
    result = CliRunner().invoke(main, ["hook", "pre-tool-use"], input=json.dumps(payload))
    assert result.exit_code == code


@pytest.mark.requirement("REQ-2026-021-F03")
@pytest.mark.spec("L2-I05")
def test_the_size_limit() -> None:
    empty = {A: b""}
    assert k_rules(empty, {A: small.code(50)}) == []
    assert k_rules(empty, {A: small.code(51)}) == ["K.d"]
    assert k_rules(empty, {**empty, B: b"y = 1\n"}) == ["K.d"]
    old = {A: small.code(60)}
    assert k_rules(old, {B: small.code(61)}, renames={A: B}) == []
    assert k_rules(empty, {A: small.code(51)}, spec=small.PLAIN_SPEC) == []


@pytest.mark.requirement("REQ-2026-021-F03")
@pytest.mark.spec("L2-I06")
def test_since_compares_with_the_commit_that_recorded_the_approval(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, {"README.md": b"r"})
    start = {"README.md": b"r", **small.approval()}
    commit(tmp_path, start)
    commit(tmp_path, {**start, A: b"1"})
    commit(tmp_path, {**start, A: b"1", B: b"2"})
    repo = GitRepo(tmp_path, "main", "HEAD")
    since = repo.since(f".specs/{small.REQ}/approval.json")
    assert [c.new_path for c in since.changes()] == [A, B]
    assert repo.since("no/such/file").changes() == repo.changes()
