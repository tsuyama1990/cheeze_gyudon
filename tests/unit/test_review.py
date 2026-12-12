import json

import pytest

from jtc_gov.derive.review import added_decisions, approval_change, design_changes
from jtc_gov.domain.models import FileChange
from tests.support.fake_repo import FakeRepo, approval_json, design_files, with_approval

REQ = "REQ-2026-099"
SPEC_PATH = f".specs/{REQ}/01_req_spec.md"
DECISIONS = f".specs/{REQ}/decisions.md"


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U06", "L2-I04")
def test_design_changes_kinds() -> None:
    base = design_files(REQ)
    head = dict(base)
    head[f".specs/{REQ}/02_system_design.md"] = b"changed\n"
    del head[f".specs/{REQ}/03_architecture.md"]
    head[f".specs/{REQ}/04_unit_tests.md"] = b"04_unit_tests.md"
    head[f".specs/{REQ}/decisions.md"] = b"not approved\n"
    head["README.md"] = b"x"
    changes = design_changes(FakeRepo(base, head), REQ)
    assert {c.name: c.kind for c in changes} == {
        "02_system_design.md": "変更",
        "03_architecture.md": "削除",
    }
    added = {f".specs/{REQ}/05_extra.md": b"a\nb\n", **base}
    only_new = design_changes(FakeRepo(base, added), REQ)
    assert only_new == [FileChange("05_extra.md", "追加", 2, 0)]


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U07", "L2-I04")
def test_design_changes_counts_lines() -> None:
    base = {SPEC_PATH: b"keep\nold1\nold2\nkeep2\n"}
    head = {SPEC_PATH: b"keep\nnew1\nnew2\nnew3\nkeep2\n"}
    assert design_changes(FakeRepo(base, head), REQ) == [FileChange("01_req_spec.md", "変更", 3, 2)]


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U07")
def test_design_changes_ignores_identical_and_undecodable_files() -> None:
    same = {SPEC_PATH: b"same\n"}
    assert design_changes(FakeRepo(same, same), REQ) == []
    binary = FakeRepo({SPEC_PATH: b"\xff"}, {SPEC_PATH: b"\xfe"})
    assert [(c.name, c.kind) for c in design_changes(binary, REQ)] == [("01_req_spec.md", "変更")]


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U08", "L2-I05")
def test_added_decisions() -> None:
    base = {DECISIONS: b"| ID | q |\n| DEC-001 | first | x |\n"}
    head = {DECISIONS: b"| ID | q |\n| DEC-001 | first | x |\n| DEC-002 | second | y |\nnote\n"}
    assert added_decisions(FakeRepo(base, head), REQ) == ["DEC-002 second"]
    rewritten = {DECISIONS: b"| ID | q |\n| DEC-001 | first | changed |\n"}
    assert added_decisions(FakeRepo(base, rewritten), REQ) == ["DEC-001 first"]
    assert added_decisions(FakeRepo({}, {}), REQ) == []
    assert added_decisions(FakeRepo({}, head), REQ) == ["DEC-001 first", "DEC-002 second"]


def _with(state: str, spec: bytes = b"a") -> dict[str, bytes]:
    return with_approval(REQ, state, spec.decode())


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U09", "L2-I06")
def test_approval_change_wording() -> None:
    nothing: dict[str, bytes] = {}
    assert approval_change(FakeRepo(nothing, _with("open")), REQ) == "新規 open"
    assert (
        approval_change(FakeRepo(_with("open"), _with("open", b"b")), REQ)
        == "open→open(ハッシュ更新)"
    )
    assert approval_change(FakeRepo(_with("open"), _with("closed")), REQ) == "open→closed"
    assert approval_change(FakeRepo(_with("open"), _with("open")), REQ) == "変更なし"
    assert approval_change(FakeRepo(nothing, nothing), REQ) == "変更なし"
    assert approval_change(FakeRepo(_with("open"), nothing), REQ) == "open→なし"


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U09")
def test_approval_change_with_an_unreadable_file() -> None:
    broken = {f".specs/{REQ}/approval.json": json.dumps({"x": 1}).encode()}
    assert approval_change(FakeRepo({}, broken), REQ) == "読めない"
    assert approval_json(REQ, "open", {}) != b""
