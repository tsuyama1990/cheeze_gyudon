import dataclasses
import json
import subprocess
import sys
from pathlib import Path

from jtc_gov.pipeline import config
from jtc_gov.pipeline.cli import CONFIG_PATH
from jtc_gov.pipeline.config import Config

EXECUTABLE = 0o755
REQ = "REQ-2026-099"
SPEC_FILE = f".specs/{REQ}/01_req_spec.md"
APPROVAL_FILE = f".specs/{REQ}/approval.json"
FAKE_SCRIPT = """\
import json, os, sys
from pathlib import Path

Path(os.environ["FAKE_RECORD"]).write_text(
    json.dumps({"args": sys.argv[1:], "stdin": sys.stdin.read(), "env": dict(os.environ)})
)
for rel, text in json.loads(os.environ.get("FAKE_WRITES", "{}")).items():
    Path(rel).parent.mkdir(parents=True, exist_ok=True)
    Path(rel).write_text(text)
print(json.dumps({"type": "result", "is_error": False, "result": "ok", "total_cost_usd": 0.01}))
"""


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)  # noqa: S603, S607


def make_root(tmp_path: Path, files: dict[str, str] | None = None) -> Path:
    root = tmp_path / "target"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    for rel, text in {SPEC_FILE: "# spec\n", **(files or {})}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "init")
    return root


def fake_config(
    tmp_path: Path, writes: dict[str, str] | None = None, gate: tuple[str, ...] = ("true",)
) -> tuple[Config, Path]:
    script = tmp_path / "fake_claude.py"
    script.write_text(f"#!{sys.executable}\n{FAKE_SCRIPT}")
    script.chmod(EXECUTABLE)
    record = tmp_path / "record.json"
    base = config.load(CONFIG_PATH)
    stages = {n: dataclasses.replace(s, gate=gate) for n, s in base.stages.items()}
    cfg = dataclasses.replace(
        base,
        stages=stages,
        claude_bin=str(script),
        launch_flags=(),
        env={**base.env, "FAKE_RECORD": str(record), "FAKE_WRITES": json.dumps(writes or {})},
    )
    return cfg, record
