from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters import ask_log, global_hook, merge_history
from jtc_gov.adapters.cli import main
from jtc_gov.derive.stats import Merge
from tests.support.stats_repo import BASE_TIME, HOUR, make_history

A = "REQ-2026-091"


@pytest.mark.requirement("REQ-2026-017-F02")
@pytest.mark.spec("L2-I01")
def test_merges_read_the_branch_start_and_the_merge_time(tmp_path: Path) -> None:
    make_history(tmp_path, [("feat/a", A, 100, 200), ("feat/b", A, 300, 500)])
    assert merge_history.merges(tmp_path) == [
        Merge(A, BASE_TIME + 300, BASE_TIME + 500),
        Merge(A, BASE_TIME + 100, BASE_TIME + 200),
    ]


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L2-I02")
def test_record_and_read_round_trip_and_survive_bad_places(tmp_path: Path) -> None:
    path = tmp_path / "asks.jsonl"
    assert ask_log.read(path) is None
    ask_log.record(path, 5, "ask", "r")
    ask_log.record(tmp_path / "asks.jsonl" / "x", 6, "ask", "r")
    assert [e.at for e in ask_log.read(path) or []] == [5]


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L2-I03")
def test_a_push_decision_is_unchanged_and_recorded(tmp_path: Path, ask_log_path: Path) -> None:
    payload: dict[str, object] = {
        "tool_name": "Bash",
        "tool_input": {"command": "git push"},
        "cwd": str(tmp_path),
    }
    outcome = global_hook.guard(payload)
    assert '"permissionDecision": "ask"' in outcome.stdout
    assert len(ask_log_path.read_text(encoding="utf-8").splitlines()) == 1


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L2-I04")
def test_an_allowed_call_leaves_no_record(tmp_path: Path, ask_log_path: Path) -> None:
    payload: dict[str, object] = {
        "tool_name": "Bash",
        "tool_input": {"command": "ls"},
        "cwd": str(tmp_path),
    }
    global_hook.guard(payload)
    assert not ask_log_path.exists()


@pytest.mark.requirement("REQ-2026-017-F02")
@pytest.mark.spec("L2-I05")
def test_stats_counts_the_asks_inside_the_span(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ask_log_path: Path
) -> None:
    make_history(tmp_path, [("feat/a", A, 0, 2 * HOUR)])
    for offset in (-10, 0, HOUR, 2 * HOUR, 2 * HOUR + 10):
        ask_log.record(ask_log_path, BASE_TIME + offset, "ask", "r")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["stats"])
    assert result.stdout.splitlines()[1] == f"{A}\t2.0\t1\t3"


@pytest.mark.requirement("REQ-2026-017-F03")
@pytest.mark.spec("L2-I06")
def test_stats_without_a_log_exits_zero(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    make_history(tmp_path, [("feat/a", A, 0, HOUR)])
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["stats"])
    assert (result.exit_code, result.stdout.splitlines()[1].endswith("\t-")) == (0, True)
