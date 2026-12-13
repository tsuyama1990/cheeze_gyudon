import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REQ_PLACEHOLDER = "<REQ>"
PYTHON_PLACEHOLDER = "<PYTHON>"
ENV_KEY = "env"
REVIEW_EVAL_KEY = "review_eval"
LIMIT_KEYS = ("miss_rate", "false_alarm_rate", "stability")


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Stage:
    name: str
    spec: tuple[str, ...]
    outputs: tuple[str, ...]
    gate: tuple[str, ...]
    gate_runs: int
    skill: str
    tools: tuple[str, ...]
    model: str
    approval: str


@dataclass(frozen=True)
class Format:
    sections: tuple[str, ...]
    item_heading: str
    fields: tuple[str, ...]
    subsections: tuple[str, ...]
    max_items: int
    empty_ok: str


@dataclass(frozen=True)
class ReviewEval:
    req: str
    runs: int
    limits: dict[str, float]


@dataclass(frozen=True)
class Config:
    stages: dict[str, Stage]
    formats: dict[str, Format]
    runs_csv: str
    prompts_dir: str
    claude_bin: str
    permission_mode: str
    setting_sources: tuple[str, ...]
    launch_flags: tuple[str, ...]
    env: dict[str, str]
    env_remove: tuple[str, ...]
    exit_refused: int
    exit_spec_changed: int
    review_eval: ReviewEval


def _table(parent: dict[str, Any], key: str) -> dict[str, Any]:
    value = parent.get(key)
    if not isinstance(value, dict):
        raise ConfigError(key)
    return value


def _str(table: dict[str, Any], key: str, default: str | None = None) -> str:
    value = table.get(key, default)
    if not isinstance(value, str):
        raise ConfigError(key)
    return value


def _int(table: dict[str, Any], key: str, default: int | None = None) -> int:
    value = table.get(key, default)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ConfigError(key)
    return value


def _strs(
    table: dict[str, Any], key: str, default: tuple[str, ...] | None = None
) -> tuple[str, ...]:
    value = table.get(key, default)
    if not isinstance(value, (list, tuple)) or not all(isinstance(v, str) for v in value):
        raise ConfigError(key)
    return tuple(value)


def _stage(name: str, table: dict[str, Any], defaults: dict[str, Any]) -> Stage:
    merged = {**defaults, **table}
    return Stage(
        name=name,
        spec=_strs(merged, "spec"),
        outputs=_strs(merged, "outputs"),
        gate=_strs(merged, "gate"),
        gate_runs=_int(merged, "gate_runs"),
        skill=_str(merged, "skill"),
        tools=_strs(merged, "tools"),
        model=_str(merged, "model"),
        approval=_str(merged, "approval"),
    )


def _format(table: dict[str, Any]) -> Format:
    return Format(
        sections=_strs(table, "sections", ()),
        item_heading=_str(table, "item_heading", ""),
        fields=_strs(table, "fields", ()),
        subsections=_strs(table, "subsections", ()),
        max_items=_int(table, "max_items", 0),
        empty_ok=_str(table, "empty_ok", ""),
    )


def _review_eval(table: dict[str, Any]) -> ReviewEval:
    limits = {
        key: float(table[key]) for key in LIMIT_KEYS if isinstance(table.get(key), (int, float))
    }
    if set(limits) != set(LIMIT_KEYS):
        raise ConfigError(REVIEW_EVAL_KEY)
    return ReviewEval(_str(table, "req"), _int(table, "runs"), limits)


def load(path: Path) -> Config:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    defaults = _table(raw, "defaults")
    stages = {n: _stage(n, t, defaults) for n, t in _table(raw, "stages").items()}
    claude = _table(raw, "claude")
    paths = _table(raw, "paths")
    exits = _table(raw, "exit")
    env = _table(claude, "env")
    if not all(isinstance(v, str) for v in env.values()):
        raise ConfigError(ENV_KEY)
    return Config(
        stages=stages,
        formats={k: _format(v) for k, v in _table(raw, "formats").items()},
        runs_csv=_str(paths, "runs_csv"),
        prompts_dir=_str(paths, "prompts_dir"),
        claude_bin=_str(claude, "bin"),
        permission_mode=_str(claude, "permission_mode"),
        setting_sources=_strs(claude, "setting_sources"),
        launch_flags=_strs(claude, "launch_flags"),
        env=dict(env),
        env_remove=_strs(claude, "env_remove"),
        exit_refused=_int(exits, "refused"),
        exit_spec_changed=_int(exits, "spec_changed"),
        review_eval=_review_eval(_table(raw, "review_eval")),
    )


def for_req(paths: tuple[str, ...], req: str) -> tuple[str, ...]:
    return tuple(
        p.replace(REQ_PLACEHOLDER, req).replace(PYTHON_PLACEHOLDER, sys.executable) for p in paths
    )
