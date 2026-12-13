from typing import Final

CLOSING_MARK: Final = "closed にする"
WITHDRAWN: Final = "withdrawn"


def blockers(state: str | None, decisions: str | None, req: str, gate_code: int) -> list[str]:
    found = []
    if state != "open":
        found.append("承認が open でない")
    lines = (decisions or "").splitlines()
    if not any(req in line and CLOSING_MARK in line for line in lines):
        found.append("完了の決定が無い")
    if gate_code != 0:
        found.append("gate が通らない")
    return found


def reopen_blockers(
    state: str | None, recorded: dict[str, str], current: dict[str, str]
) -> list[str]:
    names = sorted(recorded.keys() | current.keys())
    changed = [f"文書が変わった: {n}" for n in names if recorded.get(n) != current.get(n)]
    return ([] if state == WITHDRAWN else ["withdrawn でない"]) + changed
