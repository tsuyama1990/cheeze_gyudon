import json
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from jtc_gov.pipeline import cli as pipeline_cli
from jtc_gov.pipeline import config
from tests.support.close_repo import REQ, approval_state, make_close_repo
from tests.support.pipeline_repo import fake_config, make_root
from tests.support.review_docs import review_text

REQ_P = "REQ-2026-099"
DOCS = ("01_req_spec.md", "02_system_design.md")
GATE = (sys.executable, "-m", "jtc_gov.pipeline", "check", "rv", f".specs/{REQ_P}/review.md")


def _close(root: Path, monkeypatch: pytest.MonkeyPatch, *args: str) -> tuple[int, str]:
    monkeypatch.chdir(root)
    result = CliRunner().invoke(main, list(args))
    return result.exit_code, result.output


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L1-E03")
def test_a_complete_requirement_is_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = make_close_repo(tmp_path)
    assert _close(root, monkeypatch, "close", REQ)[0] == 0
    assert approval_state(root) == "closed"


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L1-E04")
def test_a_requirement_without_a_closing_decision_stays_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_close_repo(tmp_path, decisions="")
    code, output = _close(root, monkeypatch, "close", REQ)
    assert (code, approval_state(root), "完了の決定が無い" in output) == (1, "open", True)


def _review(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> tuple[int, Path]:
    writes = {f".specs/{REQ_P}/review.md": text}
    cfg, _ = fake_config(tmp_path, writes, gate=GATE)
    root = make_root(tmp_path, {f".specs/{REQ_P}/{n}": "# d\n" for n in DOCS})
    monkeypatch.setattr(config, "load", lambda _path: cfg)
    return pipeline_cli.main(["--root", str(root), "run", "review", "--req", REQ_P]), root


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.spec("L1-E05")
def test_the_review_leaves_a_review_and_no_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, root = _review(tmp_path, monkeypatch, review_text())
    specs = root / ".specs" / REQ_P
    assert (code, (specs / "review.md").exists(), (specs / "approval.json").exists()) == (
        0,
        True,
        False,
    )


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.spec("L1-E06")
def test_a_review_without_a_verdict_fails_the_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, _ = _review(tmp_path, monkeypatch, "## C01 t\n- Status: ok\n- Evidence: none\n")
    assert code != 0


@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L1-E07", "L2-I08")
def test_the_evaluation_prints_a_table_against_the_limits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cases = tmp_path / "cases"
    for name, expected in (("d1", "FAIL"), ("d2", "FAIL"), ("c1", "PASS")):
        (cases / name).mkdir(parents=True)
        (cases / name / "case.toml").write_text(
            f'expected = "{expected}"\ndefect = "C01"\n', encoding="utf-8"
        )
        (cases / name / "01_req_spec.md").write_text("# d\n", encoding="utf-8")
    cfg, _ = fake_config(tmp_path, {f".specs/{REQ_P}/review.md": review_text()}, gate=GATE)
    monkeypatch.setattr(config, "load", lambda _path: cfg)
    (tmp_path / "w").mkdir()
    root = make_root(tmp_path / "w")
    assert pipeline_cli.main(["--root", str(root), "review-eval", "--cases", str(cases)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [ln.split("\t")[0] for ln in lines] == [
        "miss_rate",
        "false_alarm_rate",
        "stability",
        "cost_usd",
        "seconds",
    ]
    assert lines[0].split("\t")[1:] == ["1.00", "<= 0.1", "NG"]
    assert lines[1].split("\t")[1] == "0.00"


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L1-E08")
def test_an_unchanged_withdrawn_requirement_is_reopened(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_close_repo(tmp_path, state="withdrawn")
    assert _close(root, monkeypatch, "reopen", REQ)[0] == 0
    assert approval_state(root) == "open"


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L1-E09")
def test_a_changed_withdrawn_requirement_names_the_document(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_close_repo(tmp_path, state="withdrawn")
    (root / ".specs" / REQ / "03_architecture.md").write_text("changed", encoding="utf-8")
    code, output = _close(root, monkeypatch, "reopen", REQ)
    assert (code, approval_state(root), "03_architecture.md" in output) == (1, "withdrawn", True)


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L1-E10")
def test_only_opening_an_approval_asks_the_user() -> None:
    def asks(state: str) -> bool:
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": f"gov approve {REQ} --state {state}"},
            "cwd": "/",
        }
        result = CliRunner().invoke(main, ["hook", "global-guard"], input=json.dumps(payload))
        return '"ask"' in result.stdout

    assert [asks(s) for s in ("closed", "withdrawn", "open")] == [False, False, True]
