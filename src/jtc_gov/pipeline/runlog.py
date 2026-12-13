import csv
from pathlib import Path

HEADER = [
    "at",
    "label",
    "model",
    "cost_usd",
    "seconds",
    "launches",
    "system_sha256",
    "spec_sha256",
    "spec_intact",
    "gate_exit",
]


def append(path: Path, row: list[object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.is_file()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new:
            writer.writerow(HEADER)
        writer.writerow(row)


def last(path: Path) -> dict[str, str] | None:
    if not path.is_file():
        return None
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return rows[-1] if rows else None
