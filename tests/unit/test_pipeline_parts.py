import ast
import dataclasses
import importlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from jtc_gov.pipeline import approval, config, formats, freeze, launcher, prompt, runlog
from jtc_gov.pipeline.cli import CONFIG_PATH
from jtc_gov.pipeline.config import ConfigError, Format
from tests.support.pipeline_repo import REQ, fake_config, make_root

PACKAGED = CONFIG_PATH.read_text(encoding="utf-8")


def _load(tmp_path: Path, text: str) -> config.Config:
    path = tmp_path / "pipeline.toml"
    path.write_text(text)
    return config.load(path)


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U01")
@pytest.mark.parametrize(
    ("text", "key"),
    [
        (PACKAGED.replace("[paths]", "[nopaths]"), "paths"),
        (PACKAGED.replace("gate_runs = 3", 'gate_runs = "three"', 1), "gate_runs"),
        (PACKAGED.replace('bin = "claude"', "bin = 1"), "bin"),
        (
            PACKAGED.replace(
                'CLAUDE_CODE_DISABLE_AUTO_MEMORY = "1"', "CLAUDE_CODE_DISABLE_AUTO_MEMORY = 1"
            ),
            "env",
        ),
        (PACKAGED.replace('tools = ["Read"', 'tools = [1, "Read"'), "tools"),
    ],
)
def test_a_missing_or_mistyped_key_names_the_key(tmp_path: Path, text: str, key: str) -> None:
    with pytest.raises(ConfigError, match=key):
        _load(tmp_path, text)


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U01")
def test_the_packaged_config_loads() -> None:
    cfg = config.load(CONFIG_PATH)
    assert sorted(cfg.stages) == ["review", "s1", "s2", "s3", "s4", "s5"]
    assert cfg.exit_refused == 2
    assert cfg.exit_spec_changed == 3
    assert "compileall" in cfg.stages["s4"].gate
    assert cfg.stages["s5"].gate == ("bash", "scripts/gate.sh")


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U02")
def test_a_stage_value_overrides_the_default(tmp_path: Path) -> None:
    text = PACKAGED.replace('skill = "s4-tests.md"', 'skill = "s4-tests.md"\nmodel = "opus"')
    cfg = _load(tmp_path, text)
    assert (cfg.stages["s4"].model, cfg.stages["s5"].model) == ("opus", "haiku")


@pytest.mark.requirement("REQ-2026-014-F04")
@pytest.mark.spec("L3-U03")
def test_the_interpreter_placeholder_is_replaced() -> None:
    assert config.for_req(("<PYTHON> -m x",), "REQ-1") == (f"{sys.executable} -m x",)


@pytest.mark.requirement("REQ-2026-014-F04")
@pytest.mark.spec("L3-U03")
def test_the_requirement_placeholder_is_replaced() -> None:
    assert config.for_req((".specs/<REQ>/03_architecture.md", "docs/x.md"), "REQ-1") == (
        ".specs/REQ-1/03_architecture.md",
        "docs/x.md",
    )


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U04")
def test_uncommitted_lists_changed_and_untracked_paths(tmp_path: Path) -> None:
    root = make_root(tmp_path, {"a.md": "a", "b.md": "b"})
    paths = ("a.md", "b.md", "c.md")
    assert freeze.uncommitted(root, paths) == []
    (root / "a.md").write_text("changed")
    (root / "c.md").write_text("new")
    assert freeze.uncommitted(root, paths) == ["a.md", "c.md"]
    assert freeze.uncommitted(root, ()) == []


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U05")
def test_digest_follows_content_only(tmp_path: Path) -> None:
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f.txt").write_text("one")
    base = freeze.digest(tmp_path, ("d", "missing"))
    assert freeze.digest(tmp_path, ("d", "missing")) == base
    (tmp_path / "d" / "__pycache__").mkdir()
    (tmp_path / "d" / "__pycache__" / "x.pyc").write_text("noise")
    assert freeze.digest(tmp_path, ("d",)) == base
    (tmp_path / "d" / "f.txt").write_text("onf")
    assert freeze.digest(tmp_path, ("d",)) != base


@pytest.mark.requirement("REQ-2026-014-F02")
@pytest.mark.spec("L3-U06")
def test_system_text_marks_the_skill_with_its_hash(tmp_path: Path) -> None:
    skill = tmp_path / "s9.md"
    skill.write_text("Do the thing with <PYTHON>.\n\n")
    text = prompt.system_text(skill)
    assert f"with {sys.executable}." in text
    assert text.startswith("<!-- doc: s9.md sha256=")
    assert text.endswith(f"with {sys.executable}.\n")


@pytest.mark.requirement("REQ-2026-014-F02")
@pytest.mark.spec("L3-U07")
def test_user_text_mentions_gate_runs_only_when_positive() -> None:
    assert "at most" not in prompt.user_text(("a.md",), 0)
    assert "at most 3 times" in prompt.user_text(("a.md",), 3)
    assert "- a.md" in prompt.user_text(("a.md",), 0)


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U08")
def test_command_adds_allowed_tools_only_for_a_stage_with_tools(tmp_path: Path) -> None:
    cfg, _ = fake_config(tmp_path)
    with_tools = launcher.command(cfg, cfg.stages["s1"], "sys")
    without = launcher.command(cfg, dataclasses.replace(cfg.stages["s1"], tools=()), "sys")
    assert any(a.startswith("--allowedTools=") for a in with_tools)
    assert not any(a.startswith("--allowedTools=") for a in without)
    assert not any("user" in a.split(",") for a in with_tools if a.startswith("--setting-sources"))


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U09")
def test_run_removes_the_listed_variables_and_adds_the_configured_ones(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg, record = fake_config(tmp_path)
    monkeypatch.setenv("CLAUDECODE", "1")
    root = make_root(tmp_path)
    launcher.run(cfg, launcher.command(cfg, cfg.stages["s1"], "sys"), "hello", root)
    env = json.loads(record.read_text())["env"]
    assert "CLAUDECODE" not in env
    assert env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] == "1"
    assert json.loads(record.read_text())["stdin"] == "hello"


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U10")
def test_parse_reads_the_result_event() -> None:
    ok = json.dumps({"type": "result", "total_cost_usd": 0.5, "is_error": False})
    err = json.dumps({"type": "result", "is_error": True, "result": "boom"})
    assert launcher.parse(f"not json\n{ok}\n[1]\n") == launcher.Result(ok=True, cost_usd=0.5)
    assert launcher.parse("not json\n") == launcher.Result(ok=False, error="no result event")
    assert launcher.parse(err) == launcher.Result(ok=False, error="boom")


@pytest.mark.requirement("REQ-2026-014-F01")
@pytest.mark.spec("L3-U10")
def test_run_reports_stderr_when_the_launch_gives_no_result(tmp_path: Path) -> None:
    cfg, _ = fake_config(tmp_path)
    cfg = dataclasses.replace(cfg, claude_bin="false")
    result = launcher.run(cfg, [cfg.claude_bin], "", tmp_path)
    assert (result.ok, result.error) == (False, "no result event")


@pytest.mark.requirement("REQ-2026-014-F05")
@pytest.mark.spec("L3-U11", "L3-U13")
def test_approval_state_and_snapshot(tmp_path: Path) -> None:
    assert approval.state(tmp_path, REQ) is None
    assert approval.snapshot(tmp_path, REQ) is None
    path = tmp_path / ".specs" / REQ / "approval.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"state": "open"}')
    first = approval.snapshot(tmp_path, REQ)
    assert approval.state(tmp_path, REQ) == "open"
    path.write_text('{"state": "closed"}')
    assert approval.snapshot(tmp_path, REQ) != first
    path.write_text("{broken")
    with pytest.raises(ValueError, match="Expecting"):
        approval.state(tmp_path, REQ)


@pytest.mark.requirement("REQ-2026-014-F05")
@pytest.mark.spec("L3-U12")
def test_approval_module_has_no_write_calls() -> None:
    source = Path(str(importlib.import_module("jtc_gov.pipeline.approval").__file__)).read_text()
    called = {n.attr for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Attribute)}
    names = {n.id for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Name)}
    assert not called & {"write_text", "write_bytes", "unlink", "touch", "mkdir", "rename"}
    assert "open" not in names


@pytest.mark.requirement("REQ-2026-014-F05")
@pytest.mark.spec("L3-U14")
def test_a_stage_run_never_calls_git_add(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from jtc_gov.pipeline import runner

    cfg, _ = fake_config(tmp_path, {"out.md": "x"})
    root = make_root(tmp_path)
    calls: list[list[str]] = []
    real = subprocess.run

    def spy(args: list[str], *a: object, **kw: object) -> subprocess.CompletedProcess[str]:
        calls.append(list(args))
        return real(args, *a, **kw)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", spy)
    runner.run_stage(cfg, "s1", REQ, root)
    assert calls
    assert not any("add" in c for c in calls)


FORMAT = Format(
    sections=("1. Modules",),
    item_heading=r"^## (X-\d+) \S",
    fields=("Action", "Expected"),
    subsections=("Rules",),
    max_items=2,
    empty_ok="",
)
GOOD = "## 1. Modules\n\n## X-1 one\n- Action: a\n- Expected: b\n### Rules\n"


@pytest.mark.requirement("REQ-2026-014-F03")
@pytest.mark.spec("L3-U15")
def test_check_reports_each_defect_once() -> None:
    assert formats.check(FORMAT, GOOD, "f") == []
    assert formats.check(FORMAT, GOOD.replace("## 1. Modules\n", ""), "f") == [
        "f: missing section '## 1. Modules'"
    ]
    dup = GOOD + "\n## X-1 again\n- Action: c\n- Expected: d\n### Rules\n"
    assert formats.check(FORMAT, dup, "f") == ["f: duplicate ID X-1"]
    assert formats.check(FORMAT, GOOD.replace("- Expected: b\n", ""), "f") == [
        "f: X-1 lacks '- Expected:'"
    ]
    assert formats.check(FORMAT, GOOD.replace("### Rules\n", ""), "f") == [
        "f: X-1 lacks '### Rules'"
    ]
    assert formats.check(FORMAT, "## 1. Modules\n", "f") == ["f: no item matches ^## (X-\\d+) \\S"]
    many = GOOD + "".join(
        f"\n## X-{n} t\n- Action: {n}\n- Expected: {n}\n### Rules\n" for n in (2, 3)
    )
    assert formats.check(FORMAT, many, "f") == ["f: 3 items exceed the limit 2"]
    same = GOOD + "\n## X-2 same\n- Action: A.\n- Expected: B\n### Rules\n"
    assert formats.check(FORMAT, same, "f") == [
        "f: X-2 repeats the Action and Expected of another item"
    ]


@pytest.mark.requirement("REQ-2026-014-F03")
@pytest.mark.spec("L3-U15")
def test_an_explicit_empty_marker_replaces_the_items() -> None:
    fmt = dataclasses.replace(FORMAT, empty_ok="No items")
    assert formats.check(fmt, "## 1. Modules\nNo items: nothing crosses a boundary.\n", "f") == []
    assert formats.check(fmt, "No items\n", "f") == ["f: missing section '## 1. Modules'"]


@pytest.mark.requirement("REQ-2026-014-F03")
@pytest.mark.spec("L3-U15")
def test_an_item_ends_at_the_next_heading_of_its_level_or_higher() -> None:
    text = "### 1. a\n- x: 1\n#### sub\n- y: 2\n### 2. b\n- x: 3\n## top\n"
    found = formats.blocks(text, re.compile(r"^### (\d+)\. ", re.MULTILINE))
    assert [(i, "y: 2" in b, "x: 3" in b) for i, b in found] == [
        ("1", True, False),
        ("2", False, True),
    ]


FEATURE = (
    "Feature: f\n\n  # [REQ-2026-099-F01]\n  Scenario: s\n    Given a\n    When b\n    Then c\n"
)


@pytest.mark.requirement("REQ-2026-014-F03")
@pytest.mark.spec("L3-U16")
def test_check_feature_reports_each_missing_part() -> None:
    assert formats.check_feature(FEATURE, "f") == []
    assert formats.check_feature(FEATURE.replace("Feature: f\n", ""), "f") == [
        "f: no 'Feature:' line"
    ]
    assert formats.check_feature(FEATURE.replace("    Given a\n", ""), "f") == [
        "f: 'Scenario: s' lacks 'Given'"
    ]
    assert formats.check_feature(FEATURE.replace("  # [REQ-2026-099-F01]\n", ""), "f") == [
        "f: 'Scenario: s' lacks a '# [REQ-…-Fnn]' tag on the line before"
    ]
    assert formats.check_feature("Feature: f\n", "f") == ["f: no 'Scenario:' line"]


@pytest.mark.requirement("REQ-2026-014-F06")
@pytest.mark.spec("L3-U17")
def test_append_writes_the_header_once_and_creates_the_parent(tmp_path: Path) -> None:
    path = tmp_path / "logs" / "runs.csv"
    assert runlog.last(path) is None
    runlog.append(path, list("abcdefghij"))
    runlog.append(path, list("ABCDEFGHIJ"))
    lines = path.read_text().splitlines()
    assert lines[0] == ",".join(runlog.HEADER)
    assert len(lines) == 3
    assert runlog.last(path) == dict(zip(runlog.HEADER, "ABCDEFGHIJ", strict=True))


@pytest.mark.requirement("REQ-2026-014-F06")
@pytest.mark.spec("L3-U17")
def test_last_of_a_header_only_log_is_none(tmp_path: Path) -> None:
    path = tmp_path / "runs.csv"
    path.write_text(",".join(runlog.HEADER) + "\n")
    assert runlog.last(path) is None
