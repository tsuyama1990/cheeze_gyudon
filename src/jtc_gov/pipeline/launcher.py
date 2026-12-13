import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jtc_gov.pipeline.config import Config, Stage

STDERR_TAIL = 2000
NO_RESULT = "no result event"


@dataclass(frozen=True)
class Result:
    ok: bool
    cost_usd: float = 0.0
    error: str = ""
    stdout: str = ""


def command(cfg: Config, stage: Stage, system: str, model: str = "") -> list[str]:
    tools = ",".join(stage.tools)
    cmd = [
        cfg.claude_bin,
        "-p",
        "--model",
        model or stage.model,
        "--output-format",
        "stream-json",
        "--verbose",
        "--permission-mode",
        cfg.permission_mode,
        "--append-system-prompt",
        system,
        f"--tools={tools}",
        f"--setting-sources={','.join(cfg.setting_sources)}",
        *cfg.launch_flags,
    ]
    if stage.tools:
        cmd.append(f"--allowedTools={tools}")
    return cmd


def parse(stdout: str) -> Result:
    result: dict[str, Any] | None = None
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and event.get("type") == "result":
            result = event
    if result is None:
        return Result(ok=False, error=NO_RESULT)
    failed = bool(result.get("is_error"))
    return Result(
        ok=not failed,
        cost_usd=float(result.get("total_cost_usd") or 0.0),
        error=str(result.get("result", "")) if failed else "",
    )


def run(cfg: Config, cmd: list[str], prompt: str, root: Path) -> Result:
    env = {k: v for k, v in os.environ.items() if k not in cfg.env_remove} | cfg.env
    proc = subprocess.run(  # noqa: S603
        cmd, input=prompt, capture_output=True, text=True, cwd=root, env=env, check=False
    )
    result = parse(proc.stdout)
    error = result.error or ("" if result.ok else proc.stderr[-STDERR_TAIL:])
    return Result(ok=result.ok, cost_usd=result.cost_usd, error=error, stdout=proc.stdout)
