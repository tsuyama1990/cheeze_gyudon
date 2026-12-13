import csv
import dataclasses
import json
import tomllib
from pathlib import Path

import pytest

from jtc_gov.domain.gates import DELIVERABLES
from jtc_gov.pipeline import config, formats, prompt, runner
from jtc_gov.pipeline.cli import CONFIG_PATH
from tests.support.pipeline_repo import (
    APPROVAL_FILE,
    REQ,
    SPEC_FILE,
    fake_config,
    git,
    make_root,
)

S1_OUT = f".specs/{REQ}/01_acceptance_tests.feature"
OPEN = json.dumps({"state": "open"})


def _called(record: Path) -> bool:
    return record.is_file()


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.requirement("REQ-2026-014-F05")
@pytest.mark.spec("L2-I01", "L3-U18", "L3-U19")
def test_a_stage_is_refused_before_any_launch(tmp_path: Path) -> None:
    cfg, record = fake_config(tmp_path, {S1_OUT: "x"})
    root = make_root(tmp_path, {S1_OUT: "kept"})
    (root / SPEC_FILE).write_text("changed")
    dirty = runner.run_stage(cfg, "s1", REQ, root)
    assert dirty.code == 2
    assert SPEC_FILE in dirty.reason
    git(root, "checkout", SPEC_FILE)
    no_approval = runner.run_stage(cfg, "s4", REQ, root)
    assert (no_approval.code, "no open approval" in no_approval.reason) == (2, True)
    (root / APPROVAL_FILE).write_text(OPEN)
    approved = runner.run_stage(cfg, "s1", REQ, root)
    assert (approved.code, "already has an approval" in approved.reason) == (2, True)
    assert not _called(record)
    assert (root / S1_OUT).read_text() == "kept"


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L2-I02", "L3-U18")
def test_a_changed_specification_fails_even_when_the_gate_passes(tmp_path: Path) -> None:
    cfg, _ = fake_config(tmp_path, {SPEC_FILE: "rewritten"})
    root = make_root(tmp_path)
    outcome = runner.run_stage(cfg, "s1", REQ, root)
    assert outcome.code == 3
    assert "changed the frozen specification" in outcome.reason
    assert (root / "logs/pipeline/runs.csv").read_text().splitlines()[1].split(",")[8] == "False"


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L2-I03", "L3-U18")
def test_a_passing_stage_writes_its_outputs_and_removes_the_old_ones(tmp_path: Path) -> None:
    cfg, _ = fake_config(tmp_path, {S1_OUT: "new"})
    root = make_root(tmp_path, {S1_OUT: "old"})
    outcome = runner.run_stage(cfg, "s1", REQ, root, runner.Options(model="opus", tag="-x"))
    assert (outcome.code, outcome.reason, outcome.cost_usd) == (0, "", 0.01)
    assert (root / S1_OUT).read_text() == "new"
    row = (root / "logs/pipeline/runs.csv").read_text().splitlines()[1].split(",")
    assert row[1:3] == ["s1-x", "opus"]
    assert (root / "logs/pipeline/prompts/s1.stream.jsonl").is_file()


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.requirement("REQ-2026-014-F06")
@pytest.mark.spec("L2-I04", "L3-U18")
def test_a_failing_gate_gives_its_exit_code_and_is_recorded(tmp_path: Path) -> None:
    cfg, _ = fake_config(tmp_path, {S1_OUT: "x"}, gate=("bash", "-c", "exit 1"))
    root = make_root(tmp_path)
    outcome = runner.run_stage(cfg, "s1", REQ, root)
    assert (outcome.code, outcome.reason) == (1, "gate failed with exit 1")
    assert (root / "logs/pipeline/runs.csv").read_text().splitlines()[1].endswith("True,1")


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L2-I04")
def test_a_launch_that_reports_an_error_is_named(tmp_path: Path) -> None:
    cfg, _ = fake_config(tmp_path)
    broken = tmp_path / "broken.py"
    broken.write_text(
        '#!/bin/sh\necho \'{"type": "result", "is_error": true, "result": "limit"}\'\n'
    )
    broken.chmod(0o755)
    cfg = dataclasses.replace(cfg, claude_bin=str(broken))
    outcome = runner.run_stage(cfg, "s1", REQ, make_root(tmp_path))
    assert outcome.reason == "launch failed: limit"


@pytest.mark.requirement("REQ-2026-014-F05")
@pytest.mark.spec("L2-I05", "L3-U18")
@pytest.mark.parametrize(("stage", "before"), [("s1", None), ("s4", OPEN)])
def test_a_launch_that_writes_the_approval_file_is_a_failure(
    tmp_path: Path, stage: str, before: str | None
) -> None:
    closed = json.dumps({"state": "closed"})
    cfg, _ = fake_config(tmp_path, {APPROVAL_FILE: closed})
    root = make_root(tmp_path, {APPROVAL_FILE: before} if before else None)
    outcome = runner.run_stage(cfg, stage, REQ, root)
    assert outcome.code == 2
    assert "wrote approval.json" in outcome.reason
    assert (root / APPROVAL_FILE).read_text() == closed


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L2-I06")
def test_the_launch_has_no_user_settings(tmp_path: Path) -> None:
    cfg, record = fake_config(tmp_path)
    runner.run_stage(cfg, "s1", REQ, make_root(tmp_path))
    args = json.loads(record.read_text())["args"]
    assert "--setting-sources=project,local" in args
    assert "--tools=Read,Glob,Grep,Write,Edit,Bash" in args


@pytest.mark.requirement("REQ-2026-014-F02")
@pytest.mark.spec("L2-I07")
def test_a_stage_receives_only_its_own_skill(tmp_path: Path) -> None:
    cfg, record = fake_config(tmp_path)
    runner.run_stage(cfg, "s1", REQ, make_root(tmp_path))
    args = json.loads(record.read_text())["args"]
    system = args[args.index("--append-system-prompt") + 1]
    own = (runner.SKILLS_DIR / "s1-acceptance.md").read_text().strip()[:200]
    assert own in system
    for other in ("s2-basic-design.md", "s3-detailed-design.md", "s4-tests.md", "s5-implement.md"):
        assert (runner.SKILLS_DIR / other).read_text().strip()[:60] not in system
    assert prompt.HASH_CHARS == 12


GOOD = {
    "arch": "# a\n\n## 1. Modules\n\n## 2. Contracts\n",
    "it": (
        "## L2-I01 t\n- Covers: F01\n- Modules: a\n- Precondition: p\n- Action: a\n- Expected: e\n"
    ),
    "dd": "## DD-X\n### Signature\n### Rules\n### Errors\n### Examples\n",
    "ut": "## L3-U01 t\n- Parent: P\n- Basis: F01\n- Precondition: p\n- Action: a\n- Expected: e\n",
}


@pytest.mark.requirement("REQ-2026-014-F03")
@pytest.mark.spec("L2-I08")
@pytest.mark.parametrize("kind", sorted(GOOD))
def test_each_format_accepts_the_template_and_reports_each_defect(kind: str) -> None:
    fmt = config.load(CONFIG_PATH).formats[kind]
    assert formats.check(fmt, GOOD[kind], "f") == []
    damaged = (
        GOOD[kind]
        .replace("Rules", "Ruls")
        .replace("Contracts", "Cntrcts")
        .replace("Covers", "Cvrs")
    )
    damaged = damaged.replace("Basis", "Bss")
    assert len(formats.check(fmt, damaged, "f")) == 1


@pytest.mark.requirement("REQ-2026-014-F06")
@pytest.mark.spec("L2-I10")
def test_the_run_log_has_one_header_and_the_poc_columns(tmp_path: Path) -> None:
    cfg, _ = fake_config(tmp_path, {S1_OUT: "x"})
    root = make_root(tmp_path)
    runner.run_stage(cfg, "s1", REQ, root)
    runner.run_stage(cfg, "s1", REQ, root)
    rows = list(csv.reader((root / "logs/pipeline/runs.csv").open()))
    assert len(rows) == 3
    assert rows[0] == [
        "at", "label", "model", "cost_usd", "seconds", "launches",
        "system_sha256", "spec_sha256", "spec_intact", "gate_exit",
    ]  # fmt: skip


@pytest.mark.requirement("REQ-2026-014-F04")
@pytest.mark.spec("L2-I11")
def test_the_design_stages_write_the_names_gov_approves() -> None:
    cfg = config.load(CONFIG_PATH)
    outputs = {Path(p).name for s in ("s1", "s2", "s3") for p in cfg.stages[s].outputs}
    human = {"01_req_spec.md", "02_system_design.md", "02_system_tests.md"}
    names = {n for d in DELIVERABLES for n in (d.design, d.test_spec)}
    assert outputs | human == names


@pytest.mark.requirement("REQ-2026-014-F07")
@pytest.mark.spec("L2-I13")
def test_the_quality_gate_covers_the_pipeline_package() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text())
    assert pyproject["tool"]["vulture"]["paths"] == ["src"]
    assert pyproject["tool"]["coverage"]["run"]["source"] == ["src"]
    assert "src/jtc_gov" in pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"]
    assert "uv run mypy src tests" in Path("scripts/gate.sh").read_text()
