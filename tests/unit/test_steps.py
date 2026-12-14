import pytest

from jtc_gov.adapters import global_hook
from jtc_gov.adapters.global_hook import decide_command_text, decide_write_path
from jtc_gov.derive.git_commands import GitInvocation
from jtc_gov.derive.steps import applies, note_problems, quoted, step_index
from jtc_gov.domain.steps import load, parse
from tests.support.fake_repo import FakeRepo
from tests.support.step_notes import note

REQ = "REQ-2026-099"
CFG = load()
PROBLEM = CFG.steps[0]
DECISIONS = {".specs/REQ-X/decisions.md": b"| DEC-7 | x |", "docs/a.md": b"a"}


def _problems(text: str) -> list[str]:
    return note_problems(FakeRepo({}, DECISIONS), "head", text, PROBLEM, CFG)


@pytest.mark.requirement("REQ-2026-019-F02")
@pytest.mark.spec("L3-U01")
def test_the_packaged_steps_load_in_order() -> None:
    assert (CFG.since, CFG.section) == ("REQ-2026-019", "## 納品書")
    assert [s.name for s in CFG.steps] == ["problem", "options", "choice", "impact"]
    assert all(s.items for s in CFG.steps)


@pytest.mark.requirement("REQ-2026-019-F02")
@pytest.mark.spec("L3-U02")
@pytest.mark.parametrize(
    "text",
    [
        "",
        'since = 1\nsection = "s"\nunknown = "u"\n',
        'since = "R"\nsection = "s"\nunknown = "u"\nsteps = []\n',
        'since="R"\nsection="s"\nunknown="u"\n[[steps]]\nname="a"\nfile="f"\nitems=[]',
    ],
)
def test_a_broken_definition_is_refused(text: str) -> None:
    with pytest.raises(ValueError, match=r"steps|items|since"):
        parse(text)


@pytest.mark.requirement("REQ-2026-019-F02")
@pytest.mark.spec("L3-U03")
def test_the_check_starts_at_the_since_requirement() -> None:
    reqs = ["REQ-2026-020", "REQ-2026-018", "REQ-2026-019", "REQ-X"]
    assert [applies(r, CFG) for r in reqs] == [True, False, True, False]


@pytest.mark.requirement("REQ-2026-019-F03")
@pytest.mark.spec("L3-U04")
@pytest.mark.parametrize(
    "evidence", ["file:docs/a.md", "dec:DEC-7", "cmd:pytest -q", "quote:利用者「進めて」"]
)
def test_a_complete_note_passes(evidence: str) -> None:
    assert _problems(note(PROBLEM, evidence)) == []


@pytest.mark.requirement("REQ-2026-019-F03")
@pytest.mark.spec("L3-U05")
def test_a_note_without_the_section_fails() -> None:
    assert _problems("# 成果物\n") == ["納品書の節が無い"]


@pytest.mark.requirement("REQ-2026-019-F03")
@pytest.mark.spec("L3-U06")
@pytest.mark.parametrize("old", ["P2 解決策を書いていない", "解決策を書いていない"])
def test_a_missing_or_reworded_item_fails(old: str) -> None:
    assert _problems(note(PROBLEM).replace(old, "P2 別の文")) == ["項目 P2 が無い"]


@pytest.mark.requirement("REQ-2026-019-F03")
@pytest.mark.spec("L3-U07")
def test_an_ng_item_fails() -> None:
    text = note(PROBLEM).replace("- [ok] P2", "- [ng] P2")
    assert _problems(text) == ["項目 P2 が ng"]


@pytest.mark.requirement("REQ-2026-019-F03")
@pytest.mark.spec("L3-U08")
@pytest.mark.parametrize(
    "evidence", ["見た", "file:docs/none.md", "dec:DEC-99", "cmd: ", "quote:進めて"]
)
def test_evidence_must_point_at_something(evidence: str) -> None:
    assert _problems(note(PROBLEM, evidence))[0] == "項目 P1 の根拠が無効"


@pytest.mark.requirement("REQ-2026-019-F04")
@pytest.mark.spec("L3-U09")
def test_the_step_index_of_a_path() -> None:
    paths = [
        f".specs/{REQ}/work/02_choice.md",
        f".specs/{REQ}/04_unit_tests.md",
        f".specs/{REQ}/brief.md",
    ]
    assert [step_index(p, REQ, CFG) for p in paths] == [2, len(CFG.steps), None]


@pytest.mark.requirement("REQ-2026-019-F03")
@pytest.mark.spec("L3-U10")
@pytest.mark.parametrize("line", ["", "確認していないこと:  "])
def test_what_was_not_checked_must_be_written(line: str) -> None:
    kept = [s for s in note(PROBLEM).splitlines() if not s.startswith(CFG.unknown)]
    assert _problems("\n".join([*kept, line])) == ["確認していないことが無い"]


@pytest.mark.requirement("REQ-2026-019-F01")
@pytest.mark.spec("L3-U11")
def test_a_quoted_decision_is_recognized() -> None:
    lines = ["| 利用者「進めて」 |", "利用者が承認した", "利用者「進めて"]
    assert [quoted(line) for line in lines] == [True, False, False]


@pytest.mark.requirement("REQ-2026-019-F01")
@pytest.mark.spec("L3-U12")
def test_approval_acts_get_no_confirmation() -> None:
    assert decide_command_text(f"gov approve {REQ} --state open").kind == "allow"
    path = f".specs/{REQ}/approval.json"
    assert decide_write_path(path, "feat/x", ignored=False).kind == "allow"
    assert global_hook.decide_invocation(GitInvocation("push", (), None), "feat/x").kind == "ask"


@pytest.mark.requirement("REQ-2026-019-F01")
@pytest.mark.spec("L3-U13")
def test_the_old_approval_definitions_are_gone() -> None:
    old = ["APPROVAL_ASK", "APPROVE_ASK", "APPROVE_FALLBACK", "APPROVAL_PATH", "_approve_ask"]
    assert [name for name in old if hasattr(global_hook, name)] == []
