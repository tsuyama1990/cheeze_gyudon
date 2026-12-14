import dataclasses
import json
import sys
import tomllib
from pathlib import Path

import pytest
from click.testing import CliRunner

from jtc_gov.adapters.cli import main
from jtc_gov.pipeline import cli as pipeline_cli
from jtc_gov.pipeline import config, review
from tests.support.close_repo import DECISION, REQ, approval_state, make_close_repo
from tests.support.pipeline_repo import fake_config, make_root
from tests.support.review_docs import review_text

REVIEWS = Path(__file__).parents[1] / "reviews"
DOCS = (
    "01_req_spec.md",
    "01_acceptance_tests.feature",
    "02_system_design.md",
    "02_system_tests.md",
    "03_architecture.md",
    "03_integration_tests.md",
    "04_detail_design.md",
    "04_unit_tests.md",
)


def _invoke(root: Path, monkeypatch: pytest.MonkeyPatch, *args: str) -> tuple[int, str]:
    monkeypatch.chdir(root)
    result = CliRunner().invoke(main, list(args))
    return result.exit_code, result.output


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L2-I03")
@pytest.mark.parametrize(
    ("kwargs", "code", "state"),
    [
        ({}, 0, "closed"),
        ({"decisions": "none\n"}, 1, "open"),
        ({"state": "closed"}, 1, "closed"),
        ({"gate_code": 1}, 1, "open"),
    ],
)
def test_close_closes_only_when_every_condition_holds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kwargs: dict[str, object],
    code: int,
    state: str,
) -> None:
    root = make_close_repo(tmp_path, **kwargs)  # type: ignore[arg-type]
    assert _invoke(root, monkeypatch, "close", REQ)[0] == code
    assert approval_state(root) == state


@pytest.mark.requirement("REQ-2026-018-F02")
@pytest.mark.spec("L2-I04")
def test_close_writes_what_approve_closed_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_close_repo(tmp_path, decisions=DECISION)
    _invoke(root, monkeypatch, "close", REQ)
    written = (root / ".specs" / REQ / "approval.json").read_bytes()
    _invoke(root, monkeypatch, "approve", REQ, "--state", "closed")
    assert (root / ".specs" / REQ / "approval.json").read_bytes() == written


def _stage_root(tmp_path: Path, files: dict[str, str]) -> Path:

    return make_root(tmp_path, {f".specs/{REQ_P}/{n}": "# d\n" for n in DOCS} | files)


REQ_P = "REQ-2026-099"
CLEAN_CASES = 5


def _run_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, writes: dict[str, str], *, claude: str = ""
) -> tuple[int, Path]:

    gate = (
        sys.executable,
        "-m",
        "jtc_gov.pipeline",
        "check",
        "rv",
        f".specs/{REQ_P}/review.md",
    )
    cfg, _ = fake_config(tmp_path, writes, gate=gate)
    if claude:
        cfg = dataclasses.replace(cfg, claude_bin=claude)
    root = _stage_root(tmp_path, {})
    monkeypatch.setattr(config, "load", lambda _path: cfg)
    code = pipeline_cli.main(["--root", str(root), "run", "review", "--req", REQ_P])
    return code, root


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.spec("L2-I05")
@pytest.mark.parametrize(
    ("writes", "claude", "passes"),
    [
        ({f".specs/{REQ_P}/review.md": review_text()}, "", True),
        ({f".specs/{REQ_P}/review.md": "## Verdict\n"}, "", False),
        ({}, "/nonexistent/claude", False),
    ],
)
def test_the_review_stage_writes_a_review_and_never_an_approval(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    writes: dict[str, str],
    claude: str,
    *,
    passes: bool,
) -> None:
    code, root = _run_review(tmp_path, monkeypatch, writes, claude=claude)
    assert (code == 0) is passes
    assert not (root / ".specs" / REQ_P / "approval.json").exists()


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.spec("L2-I06")
def test_the_verdict_is_read_from_the_packaged_format(tmp_path: Path) -> None:
    fmt = config.load(pipeline_cli.CONFIG_PATH).formats["rv"]
    outcomes = {}
    for name, text in {
        "pass": review_text(),
        "fail": review_text("FAIL"),
        "bad": "no verdict",
    }.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
        outcomes[name] = review.verdict(tmp_path / name, fmt)
    outcomes["none"] = review.verdict(tmp_path / "none", fmt)
    assert outcomes == {"pass": "PASS", "fail": "FAIL", "bad": "FAIL", "none": "FAIL"}


@pytest.mark.requirement("REQ-2026-018-F03")
@pytest.mark.spec("L2-I07")
def test_the_review_stage_leaves_the_other_stages_as_they_were() -> None:
    cfg = config.load(pipeline_cli.CONFIG_PATH)
    assert {n: cfg.stages[n].model for n in ("s1", "s2", "s3", "s4", "s5")} == dict.fromkeys(
        ("s1", "s2", "s3", "s4", "s5"), "haiku"
    )
    assert cfg.stages["review"].approval == "any"


@pytest.mark.requirement("REQ-2026-018-F04")
@pytest.mark.spec("L2-I09")
def test_the_seed_set_has_one_defect_per_criterion_and_five_clean_designs() -> None:

    cases = {
        p.parent.name: tomllib.loads(p.read_text("utf-8")) for p in REVIEWS.glob("*/case.toml")
    }
    assert all(all((REVIEWS / name / d).exists() for d in DOCS) for name in cases)
    defects = sorted(c["defect"] for c in cases.values() if c["expected"] == "FAIL")
    assert defects == [f"C{n:02d}" for n in range(1, 10)]
    assert sum(c["expected"] == "PASS" for c in cases.values()) == CLEAN_CASES


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L2-I10")
@pytest.mark.parametrize(
    ("state", "edit", "expected"),
    [
        ("withdrawn", False, (0, "open")),
        ("withdrawn", True, (1, "withdrawn")),
        ("open", False, (1, "open")),
        ("closed", False, (1, "closed")),
    ],
)
def test_reopen_needs_a_withdrawn_approval_and_unchanged_documents(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    state: str,
    expected: tuple[int, str],
    *,
    edit: bool,
) -> None:
    root = make_close_repo(tmp_path, state=state)
    if edit:
        (root / ".specs" / REQ / "02_system_design.md").write_text("changed", encoding="utf-8")
    exit_code, output = _invoke(root, monkeypatch, "reopen", REQ)
    assert (exit_code, approval_state(root)) == expected
    assert ("02_system_design.md" in output) is edit


@pytest.mark.requirement("REQ-2026-018-F05")
@pytest.mark.spec("L2-I11")
def test_the_hook_asks_for_no_approval_state() -> None:
    def decision(command: str) -> str:
        payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": "/"}
        out = CliRunner().invoke(main, ["hook", "global-guard"], input=json.dumps(payload)).stdout
        return "ask" if '"ask"' in out else "allow"

    assert [
        decision(f"gov approve {REQ} --state {s}") for s in ("open", "closed", "withdrawn")
    ] == [
        "allow",
        "allow",
        "allow",
    ]
