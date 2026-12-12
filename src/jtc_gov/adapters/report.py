import json
import re
from collections.abc import Mapping
from typing import Final

from jtc_gov.derive.approvals import load_approvals, valid_open, validity
from jtc_gov.derive.gates import display_gate
from jtc_gov.derive.progress import ATTENTION, steps, waiting
from jtc_gov.derive.review import added_decisions, approval_change, design_changes
from jtc_gov.domain.models import Approval, ApprovalState, CheckResult, ParseFailure, Ref, Step
from jtc_gov.domain.repo import Repo

_SHORT_MAX_LINES = 3
STATUS_SEPARATOR: Final = " \N{SINGLE RIGHT-POINTING ANGLE QUOTATION MARK} "
MINUS: Final = "\N{MINUS SIGN}"
CHANGES_MAX_LINES: Final = 20
REQUIREMENT_DIR: Final = re.compile(r"^\.specs/(REQ-\d{4}-\d{3,})/")
PROGRESS_INDENT: Final = "  "
SRC_LABEL: Final = "src/ の変更(テストまたは仕様を伴う)"


def format_findings(result: CheckResult) -> str:
    lines = [
        f"{f.rule} {f.path}: {f.message}" if f.path else f"{f.rule}: {f.message}"
        for f in result.findings
    ]
    if result.human_merge:
        lines.append(f"人間のマージが必要: {', '.join(result.human_merge)}")
    return "\n".join(lines)


def findings_json(result: CheckResult) -> str:
    return json.dumps(
        {
            "ok": result.ok,
            "findings": [
                {"rule": f.rule, "path": f.path, "message": f.message, "hint": f.hint}
                for f in result.findings
            ],
            "human_merge": list(result.human_merge),
        },
        ensure_ascii=False,
    )


def _step_text(step: Step) -> str:
    if not step.detail:
        return f"{step.name} {step.mark}"
    return (
        f"{step.name} {step.mark} {step.detail}"
        if step.mark == ATTENTION
        else f"{step.name} {step.detail}"
    )


def _steps_line(repo: Repo, req: str) -> str:
    return STATUS_SEPARATOR.join(_step_text(s) for s in steps(repo, "head", req))


def _legacy_line(repo: Repo, req: str, approval: Approval | ParseFailure) -> str:
    if isinstance(approval, ParseFailure):
        return f"{req}: 承認ファイルが読めない ({approval.reason})"
    gate = display_gate(repo, "head", req)
    if approval.state is not ApprovalState.OPEN:
        return f"{req}: {approval.state.value} / ゲート {gate}"
    reasons = validity(repo, "head", approval)
    if reasons:
        detail = "; ".join(f"{r.kind}: {r.detail}" for r in reasons)
        return f"{req}: {approval.state.value} / 失効 ({detail}) / ゲート {gate}"
    return f"{req}: {approval.state.value} / 有効 / ゲート {gate}"


def _requirements(repo: Repo, approvals: Mapping[str, Approval | ParseFailure]) -> list[str]:
    drafted = {m.group(1) for path in repo.list("head") if (m := REQUIREMENT_DIR.match(path))}
    return sorted(drafted | approvals.keys())


def _requirement_lines(repo: Repo, req: str, approval: Approval | ParseFailure | None) -> list[str]:
    head = f"{req}: 承認なし" if approval is None else _legacy_line(repo, req, approval)
    lines = [head, f"{PROGRESS_INDENT}{_steps_line(repo, req)}"]
    if (wait := waiting(repo, "head", req)) is not None:
        lines.append(f"{PROGRESS_INDENT}待ち: {wait}")
    return lines


def _verdict(repo: Repo, ref: Ref) -> str:
    opens = valid_open(repo, ref)
    if len(opens) == 1:
        return f"可能 ({opens[0].requirement})"
    return f"不可 (有効な open な承認が {len(opens)} 個)"


def _src_line(repo: Repo) -> str:
    base, head = _verdict(repo, "base"), _verdict(repo, "head")
    verdict = base if base == head else f"base: {base} / head: {head}"
    return f"{SRC_LABEL}: {verdict}"


def format_status(repo: Repo, head_label: str) -> str:
    approvals = load_approvals(repo, "head")
    lines = [f"head: {head_label}"]
    for req in (reqs := _requirements(repo, approvals)):
        lines += _requirement_lines(repo, req, approvals.get(req))
    if not reqs:
        lines.append("要件なし")
    lines.append(_src_line(repo))
    return "\n".join(lines)


def short_status(repo: Repo) -> str:
    approvals = load_approvals(repo, "head")
    opens = valid_open(repo, "head")
    summary = f"jtc-gov: 要件 {len(approvals)} 件、有効な open {len(opens)} 件"
    if len(opens) == 1:
        summary += f"、現在ゲート {display_gate(repo, 'head', opens[0].requirement)}"
        summary += f"、{_steps_line(repo, opens[0].requirement)}"
    lines = [summary]
    broken = [
        req
        for req, a in sorted(approvals.items())
        if isinstance(a, ParseFailure) or (a.state.value == "open" and validity(repo, "head", a))
    ]
    if broken:
        lines.append(f"失効または読めない承認: {', '.join(broken)}")
    lines.append(_src_line(repo))
    return "\n".join(lines[:_SHORT_MAX_LINES])


def format_changes(repo: Repo, req: str) -> str:
    lines = [f"承認: {approval_change(repo, req)}"]
    lines += [f"{c.name} {c.kind} +{c.added} {MINUS}{c.removed}" for c in design_changes(repo, req)]
    lines += [f"決定: {d}" for d in added_decisions(repo, req)]
    if len(lines) <= CHANGES_MAX_LINES:
        return "\n".join(lines)
    kept = lines[: CHANGES_MAX_LINES - 1]
    return "\n".join([*kept, f"ほか {len(lines) - len(kept)} 件"])
