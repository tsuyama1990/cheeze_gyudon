import hashlib
import subprocess
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from jtc_gov.pipeline import approval, freeze, launcher, prompt, runlog
from jtc_gov.pipeline.config import Config, ConfigError, Stage, for_req
from jtc_gov.pipeline.launcher import Result

SKILLS_DIR = Path(__file__).parent / "skills"
HASH_CHARS = 12
STREAM_SUFFIX = ".stream.jsonl"
APPROVAL_OPEN = "open"
APPROVAL_NONE = "none"
SECONDS_DIGITS = 1
LAUNCHES = 1


@dataclass(frozen=True)
class Outcome:
    code: int
    reason: str
    cost_usd: float
    seconds: float


@dataclass(frozen=True)
class Options:
    model: str = ""
    tag: str = ""


@dataclass(frozen=True)
class Verdict:
    intact: bool
    tampered: bool
    gate: int


def _refusal(cfg: Config, reason: str) -> Outcome:
    return Outcome(cfg.exit_refused, reason, 0.0, 0.0)


def _refused(cfg: Config, st: Stage, req: str, root: Path, spec: tuple[str, ...]) -> Outcome | None:
    state = approval.state(root, req)
    if st.approval == APPROVAL_OPEN and state != APPROVAL_OPEN:
        return _refusal(cfg, f"no open approval for {req}: a person approves the design first")
    if st.approval == APPROVAL_NONE and state is not None:
        return _refusal(cfg, f"{req} already has an approval ({state}): approved design stays")
    dirty = freeze.uncommitted(root, spec)
    if dirty:
        return _refusal(cfg, "spec is not frozen (commit it first): " + ", ".join(dirty))
    return None


def _code(cfg: Config, v: Verdict) -> int:
    if v.tampered:
        return cfg.exit_refused
    return v.gate if v.intact else cfg.exit_spec_changed


def _reason(v: Verdict, result: Result) -> str:
    if v.tampered:
        return "the launch wrote approval.json (left as is)"
    if not v.intact:
        return "the launch changed the frozen specification"
    if not result.ok:
        return f"launch failed: {result.error}"
    return "" if v.gate == 0 else f"gate failed with exit {v.gate}"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:HASH_CHARS]


def run_stage(
    cfg: Config, stage: str, req: str, root: Path, options: Options | None = None
) -> Outcome:
    options = options or Options()
    st = cfg.stages.get(stage)
    if st is None:
        raise ConfigError(stage)
    spec, outputs, gate_cmd = (for_req(p, req) for p in (st.spec, st.outputs, st.gate))
    refused = _refused(cfg, st, req, root, spec)
    if refused is not None:
        return refused
    for entry in outputs:
        (root / entry).unlink(missing_ok=True)
    before, approval_before = freeze.digest(root, spec), approval.snapshot(root, req)
    system = prompt.system_text(SKILLS_DIR / st.skill)
    model = options.model or st.model
    started = time.monotonic()
    command = launcher.command(cfg, st, system, model)
    result = launcher.run(cfg, command, prompt.user_text(spec, st.gate_runs), root)
    seconds = round(time.monotonic() - started, SECONDS_DIGITS)
    streams = root / cfg.prompts_dir
    streams.mkdir(parents=True, exist_ok=True)
    (streams / f"{stage}{STREAM_SUFFIX}").write_text(result.stdout, encoding="utf-8")
    verdict = Verdict(
        intact=freeze.digest(root, spec) == before,
        tampered=approval.snapshot(root, req) != approval_before,
        gate=subprocess.run(gate_cmd, cwd=root, check=False).returncode,  # noqa: S603
    )
    now = datetime.now(UTC).isoformat(timespec="seconds")
    runlog.append(
        root / cfg.runs_csv,
        [
            now,
            f"{stage}{options.tag}",
            model,
            result.cost_usd,
            seconds,
            LAUNCHES,
            _sha(system),
            before[:HASH_CHARS],
            verdict.intact,
            verdict.gate,
        ],
    )
    return Outcome(_code(cfg, verdict), _reason(verdict, result), result.cost_usd, seconds)
