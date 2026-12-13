import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters import ask_log
from jtc_gov.adapters.cli import main
from tests.support.guard_repos import bash
from tests.support.stats_repo import BASE_TIME, HOUR, make_history

A = "REQ-2026-091"


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L1-E01")
def test_a_push_decision_appends_one_json_line(tmp_path: Path, ask_log_path: Path) -> None:
    result = CliRunner().invoke(main, ["hook", "global-guard"], input=bash(tmp_path, "git push"))
    assert '"ask"' in result.stdout
    line = json.loads(ask_log_path.read_text(encoding="utf-8"))
    assert (line["decision"], isinstance(line["at"], int), bool(line["reason"])) == (
        "ask",
        True,
        True,
    )


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L1-E02")
def test_an_unwritable_log_does_not_change_the_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setattr(ask_log, "ASK_LOG", blocker / "asks.jsonl")
    result = CliRunner().invoke(main, ["hook", "global-guard"], input=bash(tmp_path, "git push"))
    assert (result.exit_code, '"ask"' in result.stdout) == (0, True)


@pytest.mark.requirement("REQ-2026-017-F02")
@pytest.mark.requirement("REQ-2026-017-F03")
@pytest.mark.spec("L1-E03")
def test_stats_reports_two_merges_and_the_span(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_history(tmp_path, [("feat/a", A, 0, HOUR), ("feat/b", A, 2 * HOUR, 4 * HOUR)])
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["stats"])
    assert result.stdout.splitlines()[1].startswith(f"{A}\t4.0\t2\t")


@pytest.mark.requirement("REQ-2026-017-F02")
@pytest.mark.requirement("REQ-2026-017-F03")
@pytest.mark.spec("L1-E04")
def test_stats_counts_three_inside_and_ignores_two_outside(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ask_log_path: Path
) -> None:
    make_history(tmp_path, [("feat/a", A, 100, 1000)])
    for at in (50, 99, 100, 500, 1000, 1001, 2000):
        ask_log.record(ask_log_path, BASE_TIME + at, "ask", "r")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["stats"])
    assert result.stdout.splitlines()[1].endswith("\t3")


@pytest.mark.requirement("REQ-2026-017-F03")
@pytest.mark.spec("L1-E05")
def test_stats_without_a_log_shows_unknown_asks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_history(tmp_path, [("feat/a", A, 0, HOUR)])
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["stats"])
    assert (result.exit_code, result.stdout.splitlines()[1].split("\t")) == (
        0,
        [A, "1.0", "1", "-"],
    )
