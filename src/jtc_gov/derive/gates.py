from jtc_gov.derive.small import documents, is_small
from jtc_gov.domain.gates import DELIVERABLES
from jtc_gov.domain.models import Ref
from jtc_gov.domain.repo import Repo
from jtc_gov.domain.steps import load as load_steps

_COMPLETE_GATE = 5


def _present(repo: Repo, ref: Ref, req: str, name: str) -> bool:
    return bool(repo.read(f".specs/{req}/{name}", ref))


def display_gate(repo: Repo, ref: Ref, req: str) -> int:
    names = documents(small=is_small(repo, ref, req, load_steps()))
    for deliverable in (d for d in DELIVERABLES if d.design in names):
        if not (
            _present(repo, ref, req, deliverable.design)
            and _present(repo, ref, req, deliverable.test_spec)
        ):
            return deliverable.gate
    return _COMPLETE_GATE
