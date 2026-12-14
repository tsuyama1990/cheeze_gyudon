"""A requirement that declares itself small: two documents and two delivery notes."""

from jtc_gov.derive.steps import step_file
from jtc_gov.domain.steps import load
from tests.support.fake_repo import approval_json
from tests.support.step_notes import QUOTED, note

REQ = "REQ-2026-099"
TAG = f"{REQ}-F01"
DECLARATION = "規模: 小\n"
SPEC = f"{DECLARATION}- **[{TAG}] x**\n"
PLAIN_SPEC = f"- **[{TAG}] x**\n"
PROBLEM, IMPACT = f".specs/{REQ}/work/00_problem.md", f".specs/{REQ}/work/03_impact.md"


def documents(spec: str = SPEC) -> dict[str, bytes]:
    return {
        f".specs/{REQ}/01_req_spec.md": spec.encode(),
        f".specs/{REQ}/01_acceptance_tests.feature": b"Feature: x\n",
    }


def notes(*, impact: bool = True, declared: bool = True) -> dict[str, bytes]:
    cfg = load()
    problem, last = cfg.steps[0], cfg.steps[-1]
    head = DECLARATION if declared else ""
    files = {
        step_file(problem, REQ): (head + note(problem)).encode(),
        f".specs/{REQ}/decisions.md": QUOTED.encode(),
    }
    return {**files, step_file(last, REQ): note(last).encode()} if impact else files


def approval(spec: str = SPEC) -> dict[str, bytes]:
    guarded = {p.rsplit("/", 1)[1]: b for p, b in documents(spec).items()}
    return {f".specs/{REQ}/approval.json": approval_json(REQ, "open", guarded)}


def approved(spec: str = SPEC) -> dict[str, bytes]:
    return {**documents(spec), **notes(), **approval(spec)}


def code(lines: int, start: int = 0) -> bytes:
    return "".join(f"x{i} = {i}\n" for i in range(start, start + lines)).encode()


def test_file(name: str) -> bytes:
    return (
        f'import pytest\n\n\n@pytest.mark.requirement("{TAG}")\n'
        f"def test_{name}() -> None:\n    pass\n"
    ).encode()
