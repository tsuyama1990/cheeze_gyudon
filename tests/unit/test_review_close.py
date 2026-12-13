from pathlib import Path
from types import SimpleNamespace

import pytest

from jtc_gov.adapters.global_hook import APPROVE_FALLBACK, decide_command_text
from jtc_gov.derive.closing import blockers, reopen_blockers
from jtc_gov.pipeline import config, evaluate, review, runner
from jtc_gov.pipeline.cli import CONFIG_PATH
from jtc_gov.pipeline.evaluate import Case, Report, Run
from tests.support.review_docs import review_text

REQ = "REQ-2026-099"
DECISION = f"| DEC-1 | d | {REQ} を closed にする | 提案 | x |"
FMT = config.load(CONFIG_PATH).formats["rv"]
DEFECT, CLEAN = Case("d", "FAIL", "C01"), Case("c", "PASS", "none")


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L3-U01")
def test_a_requirement_meeting_every_condition_has_no_blockers() -> None:
    assert blockers("open", DECISION, REQ, 0) == []


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L3-U02")
@pytest.mark.parametrize("state", ["closed", None])
def test_only_an_open_approval_can_be_closed(state: str | None) -> None:
    assert blockers(state, DECISION, REQ, 0) == ["承認が open でない"]


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L3-U03")
@pytest.mark.parametrize(
    "decisions",
    ["", "| DEC-1 | d | REQ-2026-001 を closed にする |", None, f"{REQ} を open にする"],
)
def test_a_closing_decision_for_this_requirement_is_needed(decisions: str | None) -> None:
    assert blockers("open", decisions, REQ, 0) == ["完了の決定が無い"]


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L3-U04")
def test_a_failing_gate_blocks() -> None:
    assert blockers("open", DECISION, REQ, 1) == ["gate が通らない"]


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L3-U05")
def test_every_reason_is_listed_in_order() -> None:
    assert blockers("closed", None, REQ, 2) == [
        "承認が open でない",
        "完了の決定が無い",
        "gate が通らない",
    ]


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.spec("L3-U07")
def test_a_well_formed_passing_review_passes(tmp_path: Path) -> None:
    path = tmp_path / "review.md"
    path.write_text(review_text(), encoding="utf-8")
    assert review.verdict(path, FMT) == "PASS"


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.spec("L3-U08")
@pytest.mark.parametrize(
    "text",
    [
        review_text("FAIL"),
        review_text("MAYBE"),
        "## Verdict\nPASS\n",
        review_text("PASS", ng=(4,)),
    ],
)
def test_anything_but_a_clean_pass_fails(tmp_path: Path, text: str) -> None:
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    assert review.verdict(path, FMT) == "FAIL"


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.spec("L3-U09")
def test_a_missing_review_fails(tmp_path: Path) -> None:
    assert review.verdict(tmp_path / "none.md", FMT) == "FAIL"


def _runs(case: Case, verdicts: list[str]) -> list[Run]:
    return [Run(case, v, 0.01, 2.0) for v in verdicts]


@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L3-U10")
def test_a_defect_marked_pass_counts_as_a_miss() -> None:
    runs = _runs(DEFECT, ["PASS", "FAIL", "FAIL", "FAIL"])
    assert evaluate.report(runs).miss_rate == 0.25


@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L3-U11")
def test_a_clean_design_marked_fail_is_a_false_alarm() -> None:
    runs = _runs(CLEAN, ["PASS", "PASS", "PASS", "PASS", "FAIL"])
    assert evaluate.report(runs).false_alarm_rate == pytest.approx(0.2)


@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L3-U12")
def test_stability_is_the_mean_agreement_per_case() -> None:
    runs = _runs(DEFECT, ["FAIL"] * 5) + _runs(
        Case("e", "FAIL", "C02"), ["PASS"] * 3 + ["FAIL"] * 2
    )
    assert evaluate.report(runs).stability == pytest.approx(0.8)


@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L3-U13")
def test_no_defective_runs_give_a_zero_miss_rate() -> None:
    assert evaluate.report(_runs(CLEAN, ["PASS"])).miss_rate == 0.0
    assert evaluate.report([]).cost_usd == 0.0


@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L3-U14")
def test_the_table_marks_each_limit_with_the_boundary_inside() -> None:
    limits = {"miss_rate": 0.1, "false_alarm_rate": 0.2, "stability": 0.8}
    inside = evaluate.render(Report(0.1, 0.2, 0.8, 0.01, 1.0), limits)
    outside = evaluate.render(Report(0.11, 0.21, 0.79, 0.01, 1.0), limits)
    assert [line.endswith("OK") for line in inside.splitlines()[:3]] == [True] * 3
    assert [line.endswith("NG") for line in outside.splitlines()[:3]] == [True] * 3


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L3-U15")
def test_the_packaged_config_has_the_review_stage_and_limits() -> None:
    cfg = config.load(CONFIG_PATH)
    assert {
        n: cfg.stages[n].model for n in ("s1", "s2", "s3", "s4", "s5", "review")
    } == dict.fromkeys(("s1", "s2", "s3", "s4", "s5", "review"), "haiku")
    assert (cfg.review_eval.runs, sorted(cfg.review_eval.limits)) == (
        5,
        ["false_alarm_rate", "miss_rate", "stability"],
    )


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L3-U16")
def test_unchanged_documents_can_be_reopened() -> None:
    assert reopen_blockers("withdrawn", {"a": "1", "b": "2"}, {"a": "1", "b": "2"}) == []


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L3-U17")
@pytest.mark.parametrize("state", ["open", "closed", None])
def test_only_a_withdrawn_approval_can_be_reopened(state: str | None) -> None:
    assert reopen_blockers(state, {}, {}) == ["withdrawn でない"]


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L3-U18")
def test_changed_added_and_removed_documents_are_named() -> None:
    found = reopen_blockers("withdrawn", {"a": "1", "b": "2"}, {"a": "9", "c": "3"})
    assert found == ["文書が変わった: a", "文書が変わった: b", "文書が変わった: c"]


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L3-U19")
def test_only_opening_asks() -> None:
    assert decide_command_text(f"gov approve {REQ} --state open").kind == "ask"
    assert decide_command_text(f"gov approve {REQ} --state closed").kind == "allow"
    assert decide_command_text(f"gov approve {REQ} --state withdrawn").kind == "allow"
    assert decide_command_text("gov approve").reason == APPROVE_FALLBACK


@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L3-U10")
def test_a_case_is_reviewed_under_the_evaluation_requirement_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "case"
    source.mkdir()
    (source / "case.toml").write_text('expected = "PASS"\ndefect = "none"\n', encoding="utf-8")
    (source / "01_req_spec.md").write_text("# [REQ-2026-017] t\n- [REQ-2026-017-F01]\n", "utf-8")
    seen: list[str] = []

    def fake_stage(_cfg: object, _name: str, _req: str, work: Path) -> object:
        seen.append((work / ".specs" / REQ / "01_req_spec.md").read_text(encoding="utf-8"))
        return SimpleNamespace(cost_usd=0.0, seconds=0.0)

    monkeypatch.setattr(runner, "run_stage", fake_stage)
    monkeypatch.setattr(review, "verdict", lambda _path, _fmt: "PASS")
    cfg = config.load(CONFIG_PATH)
    run = evaluate.run_case(cfg, CLEAN, source, tmp_path / "work")
    assert run.verdict == "PASS"
    assert "REQ-2026-017" not in seen[0]
    assert f"[{REQ}-F01]" in seen[0]
