import pytest

from jtc_gov.adapters.report import CHANGES_MAX_LINES, format_changes, format_status, short_status
from tests.support.fake_repo import FakeRepo, design_files, with_approval

A, B = "REQ-2026-098", "REQ-2026-099"
SPEC = "".join(f"- **[{B}-F0{n}] x**\n" for n in range(1, 5))
SEP = " \N{SINGLE RIGHT-POINTING ANGLE QUOTATION MARK} "


def _tests(tags: int) -> dict[str, bytes]:
    body = "".join(
        f'@pytest.mark.requirement("{B}-F0{n}")\ndef test_{n}() -> None: ...\n'
        for n in range(1, tags + 1)
    )
    return {"tests/unit/test_x.py": f"import pytest\n{body}".encode()}


def _same(files: dict[str, bytes]) -> FakeRepo:
    return FakeRepo(files, files)


@pytest.mark.requirement("REQ-2026-015-F01")
@pytest.mark.spec("L3-U10", "L2-I01")
def test_src_line_is_one_verdict_when_base_and_head_agree() -> None:
    out = format_status(_same(with_approval(A, "open")), "worktree")
    assert f"src/ の変更(テストまたは仕様を伴う): 可能 ({A})" in out
    assert "base:" not in out


@pytest.mark.requirement("REQ-2026-015-F01")
@pytest.mark.spec("L3-U10", "L2-I01", "L1-E01")
def test_src_line_shows_both_verdicts_when_they_differ() -> None:
    base = with_approval(A, "open")
    head = {**with_approval(A, "withdrawn"), **with_approval(B, "open")}
    out = format_status(FakeRepo(base, head), "worktree")
    assert f"base: 可能 ({A}) / head: 可能 ({B})" in out


@pytest.mark.requirement("REQ-2026-015-F01")
@pytest.mark.spec("L3-U10", "L2-I01")
def test_src_line_says_not_allowed_for_none_or_several() -> None:
    assert "不可 (有効な open な承認が 0 個)" in format_status(_same({}), "worktree")
    two = {**with_approval(A, "open"), **with_approval(B, "open")}
    assert "不可 (有効な open な承認が 2 個)" in format_status(_same(two), "worktree")


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U11", "L2-I02", "L1-E02")
def test_status_adds_named_steps_under_the_existing_line() -> None:
    files = {**with_approval(B, "open", SPEC), **_tests(3)}
    out = format_status(_same(files), "worktree")
    assert f"  設計 ✔{SEP}承認 ✔{SEP}テスト 3/4{SEP}完了 ▢" in out
    assert f"{B}: open / 有効 / ゲート 5" in out
    assert "head: worktree" in out


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U11", "L2-I03", "L1-E03")
def test_status_shows_what_waits_on_the_human() -> None:
    out = format_status(_same(design_files(B, SPEC)), "worktree")
    assert f"{B}: 承認なし" in out
    assert f"  設計 ✔{SEP}承認 ▢" in out
    assert "待ち: あなたの承認" in out
    withdrawn = format_status(_same(with_approval(B, "withdrawn", SPEC)), "worktree")
    assert "承認 取り下げ" in withdrawn
    assert "待ち" not in withdrawn


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U11", "L2-I02")
def test_status_flags_a_stale_approval_and_an_unreadable_one() -> None:
    stale = {**with_approval(B, "open", SPEC), f".specs/{B}/04_unit_tests.md": b"changed"}
    assert "承認 ! 失効" in format_status(_same(stale), "worktree")
    broken = {f".specs/{B}/approval.json": b"{"}
    assert f"{B}: 承認ファイルが読めない" in format_status(_same(broken), "worktree")


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U12")
def test_short_status_for_one_open_requirement() -> None:
    files = {**with_approval(B, "open", SPEC), **_tests(3)}
    out = short_status(_same(files))
    assert "有効な open 1 件" in out
    assert f"現在ゲート 5、設計 ✔{SEP}承認 ✔{SEP}テスト 3/4{SEP}完了 ▢" in out
    assert len(out.splitlines()) <= 3


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U12")
def test_short_status_for_none_and_for_a_stale_approval() -> None:
    none = short_status(_same({}))
    assert "有効な open 0 件" in none
    assert len(none.splitlines()) <= 3
    stale = {**with_approval(B, "open", SPEC), f".specs/{B}/04_unit_tests.md": b"changed"}
    assert f"失効または読めない承認: {B}" in short_status(_same(stale))


def _decisions(n: int) -> bytes:
    return "".join(f"| DEC-{i:03d} | question {i} | x |\n" for i in range(n)).encode()


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U13", "L2-I07")
def test_changes_lists_approval_files_and_decisions() -> None:
    base = with_approval(B, "open", SPEC)
    head = {
        **with_approval(B, "open", SPEC + "- **[REQ-2026-099-F05] y**\n"),
        f".specs/{B}/decisions.md": _decisions(1),
    }
    lines = format_changes(FakeRepo(base, head), B).splitlines()
    assert lines[0] == "承認: open→open(ハッシュ更新)"
    assert "01_req_spec.md 変更 +1 \N{MINUS SIGN}0" in lines
    assert "決定: DEC-000 question 0" in lines


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U13", "L2-I07", "L1-E05")
def test_changes_are_cut_at_the_line_limit() -> None:
    base = with_approval(B, "open", SPEC)
    head = {**base, f".specs/{B}/decisions.md": _decisions(25)}
    lines = format_changes(FakeRepo(base, head), B).splitlines()
    assert len(lines) == CHANGES_MAX_LINES
    assert lines[-1] == "ほか 7 件"


@pytest.mark.requirement("REQ-2026-015-F03")
@pytest.mark.spec("L3-U13")
def test_changes_of_an_unchanged_requirement_is_one_line() -> None:
    files = with_approval(B, "open", SPEC)
    assert format_changes(_same(files), B) == "承認: 変更なし"
