import pytest

from jtc_gov.checks.k import check_k
from jtc_gov.derive.approvals import superseded
from tests.support.fake_repo import FakeRepo, with_approval

REQ = "REQ-2026-099"
OLD = "REQ-2026-001"
THIRD = "REQ-2026-002"
SPEC = f"- **[{REQ}-F01] x**\n"
TEST = "tests/test_old.py"


def _test(tag: str, body: str = "pass") -> bytes:
    return f'@pytest.mark.requirement("{tag}")\ndef test_a():\n    {body}\n'.encode()


def _spec(declaration: str) -> str:
    return f"{SPEC}{declaration}\n"


def _k_rules(base: dict[str, bytes], head: dict[str, bytes]) -> list[str]:
    repo = FakeRepo(base, head)
    return [f.rule for f in check_k(repo, repo.changes())]


def _declaring(declaration: str) -> dict[str, bytes]:
    return {**with_approval(REQ, "open", _spec(declaration)), TEST: _test(f"{OLD}-F01")}


@pytest.mark.requirement("REQ-2026-016-F01")
@pytest.mark.spec("L3-U01", "L2-I01")
def test_the_declaration_names_the_superseded_requirements() -> None:
    base = with_approval(REQ, "open", _spec(f"置き換える要件: {OLD}, {THIRD}"))
    assert superseded(FakeRepo(base, base), REQ) == {OLD, THIRD}


@pytest.mark.requirement("REQ-2026-016-F01")
@pytest.mark.spec("L3-U02", "L3-U03", "L2-I01")
@pytest.mark.parametrize(
    "declaration", ["", "メモ 置き換える要件: REQ-2026-001", "置き換える要件: REQ-1, req-2026-001"]
)
def test_only_a_line_starting_with_the_declaration_with_real_ids_counts(declaration: str) -> None:
    base = with_approval(REQ, "open", _spec(declaration))
    assert superseded(FakeRepo(base, base), REQ) == set()


@pytest.mark.requirement("REQ-2026-016-F01")
@pytest.mark.spec("L3-U02", "L2-I01")
def test_a_requirement_without_documents_declares_nothing() -> None:
    assert superseded(FakeRepo({}, {}), REQ) == set()


@pytest.mark.requirement("REQ-2026-016-F01")
@pytest.mark.spec("L3-U04", "L2-I02", "L1-E01")
def test_k_c_allows_editing_the_tests_of_a_declared_requirement() -> None:
    base = _declaring(f"置き換える要件: {OLD}")
    changed = {**base, TEST: _test(f"{OLD}-F01", "pass  # edited"), "src/a.py": b"x"}
    assert _k_rules(base, changed) == []


@pytest.mark.requirement("REQ-2026-016-F01")
@pytest.mark.spec("L3-U05", "L2-I02", "L1-E02")
def test_k_c_still_blocks_without_a_declaration() -> None:
    base = _declaring("")
    changed = {**base, TEST: _test(f"{OLD}-F01", "pass  # edited"), "src/a.py": b"x"}
    assert _k_rules(base, changed) == ["K.c"]


@pytest.mark.requirement("REQ-2026-016-F01")
@pytest.mark.spec("L2-I02")
def test_a_declaration_added_only_in_head_does_not_help() -> None:
    base = _declaring("")
    head = {**_declaring(f"置き換える要件: {OLD}"), TEST: _test(f"{OLD}-F01", "pass  # edited")}
    assert "K.c" in _k_rules(base, {**head, "src/a.py": b"x"})


@pytest.mark.requirement("REQ-2026-016-F01")
@pytest.mark.spec("L2-I03")
def test_an_undeclared_third_requirement_is_still_blocked() -> None:
    base = {**_declaring(f"置き換える要件: {OLD}"), "tests/test_third.py": _test(f"{THIRD}-F01")}
    changed = {
        **base,
        TEST: _test(f"{OLD}-F01", "pass  # edited"),
        "tests/test_third.py": _test(f"{THIRD}-F01", "pass  # edited"),
        "src/a.py": b"x",
    }
    repo = FakeRepo(base, changed)
    messages = [f.message for f in check_k(repo, repo.changes()) if f.rule == "K.c"]
    assert len(messages) == 1
    assert THIRD in messages[0]
