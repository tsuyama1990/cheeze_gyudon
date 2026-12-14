from jtc_gov.derive.steps import step_file
from jtc_gov.domain.steps import Step, load

QUOTED = "| DEC-1 | 利用者「承認」 |"
UNKNOWN = "確認していないこと: なし以外は未確認"


def note(step: Step, evidence: str = "cmd:pytest", *, status: str = "ok") -> str:
    cfg = load()
    lines = [f"- [{status}] {i.id} {i.text} | 根拠: {evidence}" for i in step.items]
    return "\n".join([cfg.section, *lines, UNKNOWN]) + "\n"


def passing_notes(req: str, upto: int | None = None) -> dict[str, bytes]:
    """Passing notes for the first `upto` steps, with a quoted decision."""
    notes = {step_file(s, req): note(s).encode() for s in load().steps[:upto]}
    return {**notes, f".specs/{req}/decisions.md": QUOTED.encode()}
