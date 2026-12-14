import re
from typing import Final

from jtc_gov.domain.gates import DELIVERABLES
from jtc_gov.domain.models import Ref
from jtc_gov.domain.repo import Repo
from jtc_gov.domain.steps import Step, StepsConfig

REQUIREMENT_NUMBER: Final = re.compile(r"REQ-\d{4}-(\d{3,})")
ITEM_LINE: Final = re.compile(r"^- \[(ok|ng)\] (\S+) (.*?) \| 根拠: (.+)$")
QUOTE: Final = re.compile(r"利用者「[^」]+」")
QUOTE_EVIDENCE: Final = re.compile(r"quote:利用者「[^」]+」")
DECISION_ID: Final = re.compile(r"^\|\s*(DEC-\d+)\s*\|", re.MULTILINE)
DECISIONS_PATH: Final = re.compile(r"^\.specs/[^/]+/decisions\.md$")


def applies(req: str, cfg: StepsConfig) -> bool:
    number, since = REQUIREMENT_NUMBER.fullmatch(req), REQUIREMENT_NUMBER.fullmatch(cfg.since)
    if number is None or since is None:
        return False
    return int(number.group(1)) >= int(since.group(1))


def quoted(text: str) -> bool:
    return QUOTE.search(text) is not None


def _section(text: str, heading: str) -> list[str] | None:
    lines = text.splitlines()
    if heading not in lines:
        return None
    body = lines[lines.index(heading) + 1 :]
    end = next((i for i, line in enumerate(body) if line.startswith("## ")), len(body))
    return body[:end]


def _decided(repo: Repo, ref: Ref, decision: str) -> bool:
    return any(
        decision in DECISION_ID.findall((repo.read(p, ref) or b"").decode(errors="replace"))
        for p in repo.list(ref)
        if DECISIONS_PATH.match(p)
    )


def _evidence_exists(repo: Repo, ref: Ref, evidence: str) -> bool:
    kind, _, target = evidence.strip().partition(":")
    if kind == "file":
        return repo.read(target, ref) is not None
    if kind == "dec":
        return _decided(repo, ref, target)
    if kind == "cmd":
        return bool(target.strip())
    return QUOTE_EVIDENCE.fullmatch(evidence.strip()) is not None


def note_problems(repo: Repo, ref: Ref, text: str, step: Step, cfg: StepsConfig) -> list[str]:
    section = _section(text, cfg.section)
    if section is None:
        return ["納品書の節が無い"]
    found = {
        (m.group(2), m.group(3)): (m.group(1), m.group(4))
        for line in section
        if (m := ITEM_LINE.match(line))
    }
    problems = []
    for item in step.items:
        line = found.get((item.id, item.text))
        if line is None:
            problems.append(f"項目 {item.id} が無い")
        elif line[0] == "ng":
            problems.append(f"項目 {item.id} が ng")
        elif not _evidence_exists(repo, ref, line[1]):
            problems.append(f"項目 {item.id} の根拠が無効")
    if not any(s.startswith(cfg.unknown) and s.removeprefix(cfg.unknown).strip() for s in section):
        problems.append("確認していないことが無い")
    return problems


def step_file(step: Step, req: str) -> str:
    return step.file.replace("<REQ>", req)


def first_unmet(
    repo: Repo, ref: Ref, req: str, cfg: StepsConfig, before: int
) -> tuple[Step, list[str]] | None:
    for step in cfg.steps[:before]:
        path = step_file(step, req)
        raw = repo.read(path, ref)
        if raw is None:
            return step, [f"成果物が無い: {path}"]
        problems = note_problems(repo, ref, raw.decode(errors="replace"), step, cfg)
        if problems:
            return step, problems
    return None


def step_index(path: str, req: str, cfg: StepsConfig) -> int | None:
    for index, step in enumerate(cfg.steps):
        if path == step_file(step, req):
            return index
    designed = {f".specs/{req}/{n}" for d in DELIVERABLES for n in (d.design, d.test_spec)}
    return len(cfg.steps) if path in designed else None
