import re
from collections.abc import Sequence

from jtc_gov.derive.approvals import superseded, valid_open
from jtc_gov.derive.changes import changed_test_functions, related_requirements
from jtc_gov.derive.small import added_lines, is_small
from jtc_gov.domain.gates import APPROVAL_FILE, GUARDED_PREFIX, SRC_PREFIX
from jtc_gov.domain.models import Change, Finding
from jtc_gov.domain.repo import Repo
from jtc_gov.domain.steps import load as load_steps

_AUX = ("tests/", ".specs/")


def _touches(changes: Sequence[Change], prefixes: tuple[str, ...]) -> bool:
    return any(p.startswith(prefixes) for c in changes for p in c.paths())


def _guarded(path: str, req: str) -> bool:
    prefix = f".specs/{req}/"
    if not path.startswith(prefix):
        return False
    rest = path.removeprefix(prefix)
    return rest == APPROVAL_FILE or bool(re.match(GUARDED_PREFIX, rest))


def _check_size(repo: Repo, req: str) -> list[Finding]:
    cfg = load_steps()
    if not is_small(repo, "base", req, cfg):
        return []
    total = repo.since(f".specs/{req}/{APPROVAL_FILE}")
    findings: list[Finding] = []
    added = 0
    for c in total.changes():
        path = c.new_path
        if path is None or not path.startswith(SRC_PREFIX):
            continue
        if c.status == "added" and path.endswith(".py"):
            findings.append(Finding("K.d", path, "小さい要件では、新しいモジュールを足せない"))
        before = total.read(c.old_path, "base") if c.old_path else None
        added += added_lines(before, total.read(path, "head") or b"")
    limit = cfg.small.max_added_lines
    if added > limit:
        message = f"小さい要件の上限を超える: 承認からの src/ の追加 {added} 行(上限 {limit} 行)"
        findings.append(Finding("K.d", None, message))
    return findings


def check_k(repo: Repo, changes: Sequence[Change]) -> list[Finding]:
    new_behavior = _touches(changes, (SRC_PREFIX,)) and _touches(changes, _AUX)
    if not (new_behavior or changed_test_functions(repo, changes)):
        return []
    opens = valid_open(repo, "base")
    if len(opens) != 1:
        return [
            Finding("K.a", None, f"有効な承認が {len(opens)} 個", "open な承認がちょうど 1 つ必要")
        ]
    req = opens[0].requirement
    findings = _check_size(repo, req)
    findings += [
        Finding("K.b", p, "承認済みの設計ファイルは、実装の PR で変更できない")
        for c in changes
        for p in c.paths()
        if _guarded(p, req)
    ]
    findings += [
        Finding("K.c", None, f"要件 {r} は承認された要件の外", f"承認された要件は {req}")
        for r in sorted(related_requirements(repo, changes) - {req} - superseded(repo, req))
    ]
    return findings
