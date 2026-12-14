from pathlib import Path

import pytest

from jtc_gov.adapters.claude_hook import HookOutcome, judge
from jtc_gov.adapters.repo_git import push_units
from jtc_gov.domain.models import CheckResult, Finding

pytestmark = pytest.mark.requirement("REQ-2026-020-F01")

CLEAN = CheckResult((), ())
K = CheckResult((Finding("K.a", None, "x"),), ())
T = CheckResult((Finding("T.a", None, "y"),), ())


@pytest.mark.spec("L3-U01")
def test_only_the_unit_with_findings_is_named() -> None:
    outcome = judge([("aaa", CLEAN), ("bbb", K), ("ccc", CLEAN)])
    assert (outcome.exit_code, outcome.stderr) == (2, "bbb:\nK.a: x")


@pytest.mark.spec("L3-U02")
def test_other_findings_warn_and_nothing_is_silent() -> None:
    warned = judge([("aaa", T)])
    assert warned.exit_code == 0
    assert warned.stderr == "gov hook: 警告(CI で失敗します)\naaa:\nT.a: y"
    assert judge([("aaa", CLEAN)]) == HookOutcome(0)


@pytest.mark.spec("L3-U03")
def test_the_unnamed_whole_keeps_the_plain_output() -> None:
    outcome = judge([("", CheckResult((Finding("D.a", "p", "z"),), ()))])
    assert (outcome.exit_code, outcome.stderr) == (2, "D.a p: z")


@pytest.mark.spec("L3-U04")
def test_a_directory_without_git_has_no_units(tmp_path: Path) -> None:
    assert push_units(tmp_path) == []
