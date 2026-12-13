import json
from pathlib import Path
from typing import Final

from jtc_gov.derive.stats import AskEntry

ASK_LOG: Final = Path.home() / ".claude" / "gov" / "asks.jsonl"
REASON_CHARS: Final = 80


def record(path: Path, at: int, decision: str, reason: str) -> None:
    line = json.dumps(
        {"at": at, "decision": decision, "reason": reason[:REASON_CHARS]}, ensure_ascii=False
    )
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        return


def read(path: Path) -> list[AskEntry] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    entries = []
    for line in text.splitlines():
        try:
            data = json.loads(line)
            entries.append(AskEntry(int(data["at"]), str(data["decision"])))
        except (ValueError, KeyError, TypeError):
            continue
    return entries
