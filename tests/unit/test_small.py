import pytest

from jtc_gov.derive.small import added_lines, declares, documents, small_steps
from jtc_gov.domain.steps import load, parse
from tests.support.fake_repo import FakeRepo

CFG = load()
BASE = 'since = "REQ-2026-001"\nsection = "s"\nunknown = "u"\n'
STEP = '[[steps]]\nname = "a"\nfile = "f"\nitems = [{id = "A", text = "t"}]\n'
SMALL = '[small]\ndeclaration = "d"\nmax_added_lines = 1\nsteps = ["a"]\n'


@pytest.mark.requirement("REQ-2026-021-F01")
@pytest.mark.spec("L3-U01")
def test_only_a_whole_line_declares() -> None:
    repo = FakeRepo({}, {"yes": "a\n  規模: 小 \n".encode(), "no": "規模: 小ではない".encode()})
    assert [declares(repo, "head", p, CFG) for p in ("yes", "no", "none")] == [True, False, False]


@pytest.mark.requirement("REQ-2026-021-F01")
@pytest.mark.spec("L3-U02")
def test_a_small_requirement_needs_the_first_pair() -> None:
    assert documents(small=True) == ["01_req_spec.md", "01_acceptance_tests.feature"]
    assert len(documents(small=False)) == 8


@pytest.mark.requirement("REQ-2026-021-F02")
@pytest.mark.spec("L3-U03")
def test_small_steps_keep_their_order() -> None:
    assert [s.name for s in small_steps(CFG).steps] == ["problem", "impact"]


@pytest.mark.requirement("REQ-2026-021-F03")
@pytest.mark.spec("L3-U04")
def test_added_lines_counts_inserted_and_replaced_lines() -> None:
    assert added_lines(None, b"a\nb\n") == 2
    assert added_lines(b"a\nb\n", b"a\nc\nd\n") == 2
    assert added_lines(b"a\nb\n", b"a\n") == 0
    assert added_lines(b"a\n", b"a\n") == 0


@pytest.mark.requirement("REQ-2026-021-F02")
@pytest.mark.spec("L3-U05")
@pytest.mark.parametrize(
    ("table", "key"),
    [
        ("", "small"),
        (SMALL.replace("= 1", "= 0"), "max_added_lines"),
        (SMALL.replace('["a"]', '["b"]'), "steps"),
    ],
)
def test_a_broken_small_table_is_refused(table: str, key: str) -> None:
    assert parse(BASE + STEP + SMALL).small.max_added_lines == 1
    with pytest.raises(ValueError, match=key):
        parse(BASE + STEP + table)
