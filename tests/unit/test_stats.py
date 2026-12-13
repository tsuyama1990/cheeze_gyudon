from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters import ask_log, global_hook, merge_history
from jtc_gov.adapters.cli import main
from jtc_gov.derive.stats import AskEntry, Merge, Row, rows
from tests.support.stats_repo import HOUR, make_history

A = "REQ-2026-091"
B = "REQ-2026-090"


@pytest.mark.requirement("REQ-2026-017-F02")
@pytest.mark.spec("L3-U01")
def test_a_requirement_spans_from_the_first_start_to_the_last_merge() -> None:
    merges = [Merge(A, 0, HOUR), Merge(A, 2 * HOUR, 3 * HOUR)]
    assert rows(merges, None) == [Row(A, 3.0, 2, None)]


@pytest.mark.requirement("REQ-2026-017-F02")
@pytest.mark.spec("L3-U02")
def test_asks_are_counted_inside_the_span_with_both_ends() -> None:
    asks = [AskEntry(at, "ask") for at in (-1, 0, 5, 10, 11, 12)]
    assert rows([Merge(A, 0, 10)], asks)[0].asks == 3


@pytest.mark.requirement("REQ-2026-017-F03")
@pytest.mark.spec("L3-U03")
def test_unknown_asks_stay_unknown() -> None:
    assert [r.asks for r in rows([Merge(A, 0, 1), Merge(B, 0, 1)], None)] == [None, None]


@pytest.mark.requirement("REQ-2026-017-F02")
@pytest.mark.spec("L3-U04")
def test_rows_are_sorted_by_requirement_id() -> None:
    assert [r.req for r in rows([Merge(A, 0, 1), Merge(B, 0, 1)], [])] == [B, A]


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L3-U05")
def test_a_recorded_entry_is_read_back(tmp_path: Path) -> None:
    path = tmp_path / "log" / "asks.jsonl"
    ask_log.record(path, 42, "ask", "reason")
    assert ask_log.read(path) == [AskEntry(42, "ask")]


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L3-U06")
def test_recording_to_an_unwritable_path_is_silent(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    ask_log.record(blocker / "asks.jsonl", 1, "ask", "r")
    assert ask_log.read(blocker / "asks.jsonl") is None


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L3-U07")
def test_a_missing_log_is_none_and_bad_lines_are_skipped(tmp_path: Path) -> None:
    path = tmp_path / "asks.jsonl"
    assert ask_log.read(path) is None
    path.write_text('not json\n{"at": "x"}\n{"at": 7, "decision": "deny"}\n', encoding="utf-8")
    assert ask_log.read(path) == [AskEntry(7, "deny")]


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L3-U08")
def test_a_long_reason_is_cut(tmp_path: Path) -> None:
    path = tmp_path / "asks.jsonl"
    ask_log.record(path, 1, "ask", "x" * (ask_log.REASON_CHARS + 20))
    assert path.read_text(encoding="utf-8").count("x") == ask_log.REASON_CHARS


@pytest.mark.requirement("REQ-2026-017-F02")
@pytest.mark.spec("L3-U09")
def test_a_merge_without_a_requirement_id_is_skipped(tmp_path: Path) -> None:
    make_history(tmp_path, [("feat/a", "no id", 10, 20), ("feat/b", A, 30, 40)])
    assert [m.req for m in merge_history.merges(tmp_path)] == [A]


@pytest.mark.requirement("REQ-2026-017-F01")
@pytest.mark.spec("L3-U10")
def test_guard_records_asks_only(tmp_path: Path, ask_log_path: Path) -> None:
    def payload(command: str) -> dict[str, object]:
        return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(tmp_path)}

    global_hook.guard(payload("git status"))
    assert ask_log.read(ask_log_path) is None
    global_hook.guard(payload("git push"))
    entries = ask_log.read(ask_log_path)
    assert entries is not None
    assert [e.decision for e in entries] == ["ask"]


@pytest.mark.requirement("REQ-2026-017-F03")
@pytest.mark.spec("L3-U11")
def test_the_table_shows_a_dash_for_unknown_asks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_history(tmp_path, [("feat/a", A, 0, HOUR)])
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["stats"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[1] == f"{A}\t1.0\t1\t-"
