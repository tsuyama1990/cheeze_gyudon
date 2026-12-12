import difflib
from typing import Final, Literal

from jtc_gov.derive.approvals import load_approvals
from jtc_gov.domain.gates import APPROVED_FILE_PATTERN
from jtc_gov.domain.models import Approval, FileChange, ParseFailure
from jtc_gov.domain.repo import Repo

DECISIONS_FILE: Final = "decisions.md"
DECISION_ROW: Final = "| DEC-"
UNCHANGED: Final = "変更なし"
HASH_UPDATE: Final = "open→open(ハッシュ更新)"
UNREADABLE: Final = "読めない"
ABSENT: Final = "なし"


def _lines(raw: bytes | None) -> list[str]:
    return [] if raw is None else raw.decode("utf-8", errors="replace").splitlines()


def _count(old: list[str], new: list[str]) -> tuple[int, int]:
    marks = [d[:2] for d in difflib.ndiff(old, new)]
    return marks.count("+ "), marks.count("- ")


def _kind(old: bytes | None, new: bytes | None) -> Literal["追加", "変更", "削除"]:
    if old is None:
        return "追加"
    return "削除" if new is None else "変更"


def design_changes(repo: Repo, req: str) -> list[FileChange]:
    prefix = f".specs/{req}/"
    names = sorted(
        {
            p.removeprefix(prefix)
            for ref in ("base", "head")
            for p in repo.list(ref)
            if p.startswith(prefix) and APPROVED_FILE_PATTERN.match(p.removeprefix(prefix))
        }
    )
    out: list[FileChange] = []
    for name in names:
        old, new = repo.read(prefix + name, "base"), repo.read(prefix + name, "head")
        if old == new:
            continue
        added, removed = _count(_lines(old), _lines(new))
        out.append(FileChange(name, _kind(old, new), added, removed))
    return out


def _decision_rows(raw: bytes | None) -> list[str]:
    return [line for line in _lines(raw) if line.startswith(DECISION_ROW)]


def added_decisions(repo: Repo, req: str) -> list[str]:
    path = f".specs/{req}/{DECISIONS_FILE}"
    before = set(_decision_rows(repo.read(path, "base")))
    rows = [r for r in _decision_rows(repo.read(path, "head")) if r not in before]
    return [" ".join(cell.strip() for cell in row.split("|")[1:3]) for row in rows]


def approval_change(repo: Repo, req: str) -> str:
    before, after = (load_approvals(repo, ref).get(req) for ref in ("base", "head"))
    if isinstance(before, ParseFailure) or isinstance(after, ParseFailure):
        return UNREADABLE
    if before == after:
        return UNCHANGED
    if before is None:
        return f"新規 {_state(after)}"
    if _state(before) == _state(after) == "open":
        return HASH_UPDATE
    return f"{_state(before)}→{_state(after)}"


def _state(approval: Approval | None) -> str:
    return ABSENT if approval is None else approval.state.value


def drafted(repo: Repo, req: str) -> bool:
    prefix = f".specs/{req}/"
    return any(p.startswith(prefix) for ref in ("base", "head") for p in repo.list(ref))
