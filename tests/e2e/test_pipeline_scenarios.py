import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from jtc_gov.pipeline import cli, config
from jtc_gov.pipeline.config import Config
from tests.support.pipeline_repo import REQ, SPEC_FILE, fake_config, git, make_root

DESIGN = f".specs/{REQ}"
FEATURE = (
    "Feature: f\n\n  # [REQ-2026-099-F01]\n  Scenario: s\n    Given a\n    When b\n    Then c\n"
)
ARCH = "# a\n\n## 1. Modules\n\n## 2. Contracts\n"
IT = "## L2-I01 t\n- Covers: F01\n- Modules: a\n- Precondition: p\n- Action: a\n- Expected: e\n"
DD = "## DD-X\n### Signature\n### Rules\n### Errors\n### Examples\n"
UT = "## L3-U01 t\n- Parent: P\n- Basis: F01\n- Precondition: p\n- Action: a\n- Expected: e\n"


def _run(monkeypatch: pytest.MonkeyPatch, cfg: Config, root: Path, *args: str) -> int:
    monkeypatch.setattr(config, "load", lambda _path: cfg)
    return cli.main(["--root", str(root), *args])


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L1-E01")
def test_an_uncommitted_spec_is_refused_without_a_launch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg, record = fake_config(tmp_path)
    root = make_root(tmp_path)
    (root / SPEC_FILE).write_text("changed")
    assert _run(monkeypatch, cfg, root, "run", "s1", "--req", REQ) == 2
    assert SPEC_FILE in capsys.readouterr().err
    assert not record.exists()


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L1-E02")
def test_a_launch_that_rewrites_the_spec_exits_3(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg, _ = fake_config(tmp_path, {SPEC_FILE: "rewritten"})
    root = make_root(tmp_path)
    assert _run(monkeypatch, cfg, root, "run", "s1", "--req", REQ) == 3
    rows = list(csv.reader((root / "logs/pipeline/runs.csv").open()))
    assert rows[1][8] == "False"


@pytest.mark.requirement("REQ-2026-014-F02")
@pytest.mark.spec("L1-E03")
def test_stage_s3_gets_the_s3_skill_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg, record = fake_config(tmp_path)
    root = make_root(tmp_path)
    _run(monkeypatch, cfg, root, "run", "s3", "--req", REQ)
    args = json.loads(record.read_text())["args"]
    system = args[args.index("--append-system-prompt") + 1]
    assert "write the detailed design and the unit test plan" in system
    for other in (
        "write the acceptance scenarios",
        "write the test code",
        "write the implementation",
    ):
        assert other not in system


@pytest.mark.requirement("REQ-2026-014-F03")
@pytest.mark.spec("L1-E04")
def test_check_reports_defects_and_passes_good_artifacts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make_root(
        tmp_path, {"f.feature": FEATURE, "arch.md": ARCH, "it.md": IT, "dd.md": DD, "ut.md": UT}
    )
    for kind, name in (
        ("at", "f.feature"),
        ("arch", "arch.md"),
        ("it", "it.md"),
        ("dd", "dd.md"),
        ("ut", "ut.md"),
    ):
        assert cli.main(["--root", str(root), "check", kind, name]) == 0
    (root / "bad.md").write_text("# nothing\n")
    capsys.readouterr()
    assert cli.main(["--root", str(root), "check", "arch", "bad.md"]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "bad.md: missing section '## 1. Modules'",
        "bad.md: missing section '## 2. Contracts'",
    ]


@pytest.mark.requirement("REQ-2026-014-F04")
@pytest.mark.spec("L1-E05")
def test_s1_to_s3_write_the_files_gov_approves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    writes = {
        f"{DESIGN}/01_acceptance_tests.feature": FEATURE,
        f"{DESIGN}/03_architecture.md": ARCH,
        f"{DESIGN}/03_integration_tests.md": IT,
        f"{DESIGN}/04_detail_design.md": DD,
        f"{DESIGN}/04_unit_tests.md": UT,
    }
    cfg, _ = fake_config(tmp_path, writes)
    root = make_root(tmp_path)
    codes = []
    for stage in ("s1", "s2", "s3"):
        codes.append(_run(monkeypatch, cfg, root, "run", stage, "--req", REQ))
        git(root, "add", ".")
        git(root, "commit", "-qm", stage)
    assert codes == [0, 0, 0]
    assert all((root / p).is_file() for p in writes)


@pytest.mark.requirement("REQ-2026-014-F05")
@pytest.mark.spec("L1-E06")
def test_s4_without_an_approval_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg, record = fake_config(tmp_path)
    assert _run(monkeypatch, cfg, make_root(tmp_path), "run", "s4", "--req", REQ) == 2
    assert "no open approval" in capsys.readouterr().err
    assert not record.exists()


@pytest.mark.requirement("REQ-2026-014-F05")
@pytest.mark.spec("L1-E07")
def test_a_launch_that_writes_approval_json_is_recorded_as_a_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg, _ = fake_config(tmp_path, {f"{DESIGN}/approval.json": '{"state": "open"}'})
    root = make_root(tmp_path)
    assert _run(monkeypatch, cfg, root, "run", "s3", "--req", REQ) == 2
    assert "wrote approval.json" in capsys.readouterr().err
    assert (root / "logs/pipeline/runs.csv").is_file()


@pytest.mark.requirement("REQ-2026-014-F06")
@pytest.mark.spec("L1-E08")
def test_two_runs_give_one_header_and_two_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg, _ = fake_config(tmp_path)
    root = make_root(tmp_path)
    assert _run(monkeypatch, cfg, root, "status") == 0
    assert capsys.readouterr().out.strip() == "no runs yet"
    for _ in range(2):
        _run(monkeypatch, cfg, root, "run", "s1", "--req", REQ)
    assert len((root / "logs/pipeline/runs.csv").read_text().splitlines()) == 3
    _run(monkeypatch, cfg, root, "status")
    assert "label=s1" in capsys.readouterr().out
    _run(monkeypatch, cfg, root, "list")
    assert capsys.readouterr().out.split() == ["s1", "s2", "s3", "s4", "s5", "review"]


@pytest.mark.requirement("REQ-2026-014-F08")
@pytest.mark.spec("L2-I12")
def test_the_module_entry_point_lists_the_stages(tmp_path: Path) -> None:
    root = make_root(tmp_path)
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "jtc_gov.pipeline", "--root", str(root), "list"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode, done.stdout.split()) == (0, ["s1", "s2", "s3", "s4", "s5", "review"])


@pytest.mark.requirement("REQ-2026-014-F08")
@pytest.mark.spec("L1-E10", "L2-I12", "L3-U20")
def test_bad_input_exits_2_with_one_line_on_stderr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg, _ = fake_config(tmp_path)
    root = make_root(tmp_path)
    not_git = tmp_path / "plain"
    not_git.mkdir()
    cases = [
        (root, ["run", "nope", "--req", REQ]),
        (root, ["run", "s1"]),
        (root, []),
        (root, ["check", "nope", "x.md"]),
        (root, ["check", "arch", "missing.md"]),
        (not_git, ["list"]),
    ]
    for where, args in cases:
        assert _run(monkeypatch, cfg, where, *args) == 2
        err = capsys.readouterr().err.strip().splitlines()
        assert len(err) == 1
        assert "Traceback" not in err[0]
    monkeypatch.setattr(
        config, "load", lambda _p: (_ for _ in ()).throw(config.ConfigError("paths"))
    )
    assert cli.main(["--root", str(root), "list"]) == 2
    assert capsys.readouterr().err.strip() == "error: paths"
