import json
from pathlib import Path

import pytest

from jtc_gov.derive.markers import tested_tags
from jtc_gov.derive.progress import steps, waiting
from jtc_gov.domain.models import Step
from tests.support.fake_repo import FakeRepo, design_files, with_approval

REQ = "REQ-2026-099"
TAGS = [f"{REQ}-F0{n}" for n in range(1, 5)]
SPEC = "".join(f"- **[{t}] x**\n" for t in TAGS)


def _test_file(tags: list[str]) -> bytes:
    body = "".join(
        f'@pytest.mark.requirement("{t}")\ndef test_{i}() -> None: ...\n'
        for i, t in enumerate(tags)
    )
    return f"import pytest\n{body}".encode()


def _repo(files: dict[str, bytes], tested: list[str] | None = None) -> FakeRepo:
    extra = {"tests/unit/test_x.py": _test_file(tested)} if tested is not None else {}
    return FakeRepo({}, {**files, **extra})


def _by_name(repo: FakeRepo) -> dict[str, Step]:
    return {s.name: s for s in steps(repo, "head", REQ)}


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U01", "L2-I02")
def test_design_step_counts_the_eight_documents() -> None:
    full = design_files(REQ, SPEC)
    assert _by_name(_repo(full))["設計"] == Step("設計", "✔")
    seven = {p: b for p, b in full.items() if not p.endswith("04_unit_tests.md")}
    assert _by_name(_repo(seven))["設計"] == Step("設計", "▢", "7/8")
    empty = {**full, f".specs/{REQ}/02_system_tests.md": b""}
    assert _by_name(_repo(empty))["設計"] == Step("設計", "▢", "7/8")


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U02", "L2-I02")
def test_approval_step_for_each_state() -> None:
    assert _by_name(_repo(design_files(REQ, SPEC)))["承認"] == Step("承認", "▢")
    assert _by_name(_repo(with_approval(REQ, "open", SPEC)))["承認"] == Step("承認", "✔")
    stale = {**with_approval(REQ, "open", SPEC), f".specs/{REQ}/04_unit_tests.md": b"changed"}
    broken = _by_name(_repo(stale))["承認"]
    assert broken.mark == "!"
    assert "04_unit_tests.md" in broken.detail
    assert _by_name(_repo(with_approval(REQ, "closed", SPEC)))["承認"] == Step("承認", "✔")
    assert _by_name(_repo(with_approval(REQ, "withdrawn", SPEC)))["承認"] == Step(
        "承認", "▢", "取り下げ"
    )


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U02")
def test_unreadable_approval_is_flagged() -> None:
    files = {
        **design_files(REQ, SPEC),
        f".specs/{REQ}/approval.json": json.dumps({"x": 1}).encode(),
    }
    assert _by_name(_repo(files))["承認"].mark == "!"


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U03", "L2-I02")
def test_test_step_counts_tagged_requirements() -> None:
    files = with_approval(REQ, "open", SPEC)
    assert _by_name(_repo(files))["テスト"] == Step("テスト", "▢", "0/4")
    assert _by_name(_repo(files, TAGS[:3]))["テスト"] == Step("テスト", "▢", "3/4")
    assert _by_name(_repo(files, TAGS))["テスト"] == Step("テスト", "✔")
    no_tags = with_approval(REQ, "open", "no tags here\n")
    assert _by_name(_repo(no_tags))["テスト"] == Step("テスト", "▢", "タグなし")


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U03")
def test_test_step_reports_an_unreadable_spec() -> None:
    files = {**with_approval(REQ, "open", SPEC), f".specs/{REQ}/01_req_spec.md": b"\xff\xfe"}
    assert _by_name(_repo(files))["テスト"].mark == "!"


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U04", "L2-I02")
def test_completion_step_follows_the_closed_state() -> None:
    assert _by_name(_repo(with_approval(REQ, "closed", SPEC)))["完了"].mark == "✔"
    assert _by_name(_repo(with_approval(REQ, "open", SPEC)))["完了"].mark == "▢"


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U04")
def test_steps_come_in_a_fixed_order() -> None:
    names = [s.name for s in steps(_repo(with_approval(REQ, "open", SPEC)), "head", REQ)]
    assert names == ["設計", "承認", "テスト", "完了"]


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U05", "L2-I03")
def test_waiting_for_the_human_approval() -> None:
    def wait(files: dict[str, bytes]) -> str | None:
        return waiting(_repo(files), "head", REQ)

    assert wait(design_files(REQ, SPEC)) == "あなたの承認"
    stale = {**with_approval(REQ, "open", SPEC), f".specs/{REQ}/04_unit_tests.md": b"changed"}
    assert wait(stale) == "あなたの承認"
    assert wait(with_approval(REQ, "open", SPEC)) is None
    assert wait(with_approval(REQ, "withdrawn", SPEC)) is None
    assert wait(with_approval(REQ, "closed", SPEC)) is None
    seven = {p: b for p, b in design_files(REQ, SPEC).items() if not p.endswith("04_unit_tests.md")}
    assert wait(seven) is None


@pytest.mark.requirement("REQ-2026-015-F02")
@pytest.mark.spec("L3-U19", "L2-I13")
def test_tested_tags_are_defined_once_in_derive() -> None:
    checks = Path(__file__).parents[2] / "src" / "jtc_gov" / "checks" / "d.py"
    assert "def _tested_tags" not in checks.read_text(encoding="utf-8")
    assert tested_tags(_repo({}, TAGS[:2]), "head") == set(TAGS[:2])
