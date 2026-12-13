import hashlib
from pathlib import Path

HASH_CHARS = 12


def system_text(skill_path: Path) -> str:
    body = skill_path.read_text(encoding="utf-8").strip()
    mark = hashlib.sha256(body.encode()).hexdigest()[:HASH_CHARS]
    return f"<!-- doc: {skill_path.name} sha256={mark} -->\n{body}\n"


def user_text(spec: tuple[str, ...], gate_runs: int) -> str:
    paths = "\n".join(f"- {p}" for p in spec)
    text = f"Frozen specification (read only; do not change):\n{paths}\n"
    if gate_runs:
        text += (
            f"You may run the gate or check at most {gate_runs} times. If it still fails, stop.\n"
        )
    return text
