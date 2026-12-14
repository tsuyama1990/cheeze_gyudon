from typing import Final

from jtc_gov.derive.approvals import load_approvals, spec_tags, validity
from jtc_gov.derive.markers import tested_tags
from jtc_gov.derive.small import documents, is_small
from jtc_gov.domain.models import Approval, ApprovalState, ParseFailure, Ref, Step
from jtc_gov.domain.repo import Repo
from jtc_gov.domain.steps import load as load_steps

DONE: Final = "✔"
TODO: Final = "▢"
ATTENTION: Final = "!"
WAITING_FOR_HUMAN: Final = "あなたの承認"
WITHDRAWN: Final = "取り下げ"
NO_TAGS: Final = "タグなし"


def _design(repo: Repo, ref: Ref, req: str) -> Step:
    names = documents(small=is_small(repo, ref, req, load_steps()))
    present = sum(bool(repo.read(f".specs/{req}/{n}", ref)) for n in names)
    return (
        Step("設計", DONE)
        if present == len(names)
        else Step("設計", TODO, f"{present}/{len(names)}")
    )


def _approval(repo: Repo, ref: Ref, req: str) -> Step:
    approval = load_approvals(repo, ref).get(req)
    if isinstance(approval, ParseFailure):
        return Step("承認", ATTENTION, "読めない")
    if approval is None:
        return Step("承認", TODO)
    if approval.state is ApprovalState.WITHDRAWN:
        return Step("承認", TODO, WITHDRAWN)
    if approval.state is ApprovalState.CLOSED:
        return Step("承認", DONE)
    reasons = validity(repo, ref, approval)
    return (
        Step("承認", ATTENTION, "失効: " + ", ".join(r.detail for r in reasons))
        if reasons
        else Step("承認", DONE)
    )


def _tests(repo: Repo, ref: Ref, req: str) -> Step:
    tags = spec_tags(repo, ref, req)
    if isinstance(tags, ParseFailure):
        return Step("テスト", ATTENTION, "仕様が読めない")
    if not tags:
        return Step("テスト", TODO, NO_TAGS)
    covered = len(tags & tested_tags(repo, ref))
    if covered == len(tags):
        return Step("テスト", DONE)
    return Step("テスト", TODO, f"{covered}/{len(tags)}")


def _completion(repo: Repo, ref: Ref, req: str) -> Step:
    approval = load_approvals(repo, ref).get(req)
    closed = isinstance(approval, Approval) and approval.state is ApprovalState.CLOSED
    return Step("完了", DONE if closed else TODO)


def steps(repo: Repo, ref: Ref, req: str) -> list[Step]:
    return [f(repo, ref, req) for f in (_design, _approval, _tests, _completion)]


def waiting(repo: Repo, ref: Ref, req: str) -> str | None:
    design, approval = _design(repo, ref, req), _approval(repo, ref, req)
    needs_approval = approval.mark == ATTENTION or (
        approval.mark == TODO and approval.detail != WITHDRAWN
    )
    return WAITING_FOR_HUMAN if design.mark == DONE and needs_approval else None
