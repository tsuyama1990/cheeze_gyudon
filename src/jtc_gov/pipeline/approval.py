import hashlib
import json
from pathlib import Path

APPROVAL_PATH = ".specs/{req}/approval.json"


def _path(root: Path, req: str) -> Path:
    return root / APPROVAL_PATH.format(req=req)


def state(root: Path, req: str) -> str | None:
    path = _path(root, req)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return str(data["state"])


def snapshot(root: Path, req: str) -> str | None:
    path = _path(root, req)
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()
