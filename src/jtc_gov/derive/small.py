from dataclasses import replace
from difflib import SequenceMatcher

from jtc_gov.domain.gates import DELIVERABLES, SPEC_FILE
from jtc_gov.domain.models import Ref
from jtc_gov.domain.repo import Repo
from jtc_gov.domain.steps import StepsConfig


def declares(repo: Repo, ref: Ref, path: str, cfg: StepsConfig) -> bool:
    raw = repo.read(path, ref) or b""
    lines = raw.decode("utf-8", errors="replace").splitlines()
    return cfg.small.declaration in (line.strip() for line in lines)


def is_small(repo: Repo, ref: Ref, req: str, cfg: StepsConfig) -> bool:
    return declares(repo, ref, f".specs/{req}/{SPEC_FILE}", cfg)


def documents(*, small: bool) -> list[str]:
    """Design documents a requirement needs; a small one needs the first pair only."""
    pairs = DELIVERABLES[:1] if small else DELIVERABLES
    return [name for d in pairs for name in (d.design, d.test_spec)]


def small_steps(cfg: StepsConfig) -> StepsConfig:
    return replace(cfg, steps=tuple(s for s in cfg.steps if s.name in cfg.small.steps))


def added_lines(before: bytes | None, after: bytes) -> int:
    old, new = (before or b"").splitlines(), after.splitlines()
    codes = SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes()
    return sum(j2 - j1 for tag, _, _, j1, j2 in codes if tag in ("insert", "replace"))
