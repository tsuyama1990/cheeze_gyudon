import re
from pathlib import Path
from typing import Final

from jtc_gov.pipeline import formats
from jtc_gov.pipeline.config import Format

PASS: Final = "PASS"  # noqa: S105
FAIL: Final = "FAIL"
VERDICT_SECTION: Final = re.compile(r"(?ms)^## Verdict\s*\n\s*(\S+)")
NG_STATUS: Final = re.compile(r"(?mi)^-\s*Status:\s*ng\b")


def verdict(path: Path, fmt: Format) -> str:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return FAIL
    found = VERDICT_SECTION.search(text)
    if formats.check(fmt, text, path.name) or found is None or NG_STATUS.search(text):
        return FAIL
    return PASS if found.group(1).strip(".") == PASS else FAIL
