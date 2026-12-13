import re

from jtc_gov.pipeline.config import Format

FEATURE_KIND = "at"
STEP_WORDS = ("Given", "When", "Then")
TAG_LINE = re.compile(r"^\s*#\s*\[REQ-\d{4}-\d{3,}-F\d{2}\]")
SCENARIO = re.compile(r"^\s*Scenario(?: Outline)?:")
FEATURE = re.compile(r"^\s*Feature:", re.MULTILINE)
HEADING_LEVEL = re.compile(r"^(#+) ", re.MULTILINE)


def blocks(text: str, heading: re.Pattern[str]) -> list[tuple[str, str]]:
    matches = list(heading.finditer(text))
    out = []
    for m in matches:
        level = len(text[m.start() :].split(" ", 1)[0])
        end = len(text)
        for nxt in HEADING_LEVEL.finditer(text, m.end()):
            if len(nxt.group(1)) <= level:
                end = nxt.start()
                break
        out.append((m.group(1), text[m.start() : end]))
    return out


def field(body: str, name: str) -> str:
    m = re.search(rf"(?m)^- {re.escape(name)}:[ \t]*(.*)$", body)
    return m.group(1) if m else ""


def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower().replace("`", "")).strip().rstrip(".")


def _items(fmt: Format, text: str, label: str) -> list[str]:
    items = blocks(text, re.compile(fmt.item_heading, re.MULTILINE))
    if not items:
        return [f"{label}: no item matches {fmt.item_heading}"]
    ids = [i for i, _ in items]
    found = [f"{label}: duplicate ID {i}" for i in sorted({x for x in ids if ids.count(x) > 1})]
    if fmt.max_items and len(items) > fmt.max_items:
        found.append(f"{label}: {len(items)} items exceed the limit {fmt.max_items}")
    seen: set[tuple[str, str]] = set()
    for item_id, body in items:
        pair = (normalize(field(body, "Action")), normalize(field(body, "Expected")))
        if pair != ("", "") and pair in seen:
            found.append(f"{label}: {item_id} repeats the Action and Expected of another item")
        seen.add(pair)
        found += [
            f"{label}: {item_id} lacks '- {f}:'"
            for f in fmt.fields
            if not re.search(rf"(?m)^- {re.escape(f)}:[ \t]*\S", body)
        ]
        found += [
            f"{label}: {item_id} lacks '### {s}'"
            for s in fmt.subsections
            if not re.search(rf"(?m)^### {re.escape(s)}\s*$", body)
        ]
    return found


def check(fmt: Format, text: str, label: str) -> list[str]:
    found = [
        f"{label}: missing section '## {s}'"
        for s in fmt.sections
        if not re.search(rf"(?m)^## {re.escape(s)}\s*$", text)
    ]
    if fmt.item_heading and not (fmt.empty_ok and fmt.empty_ok in text):
        found += _items(fmt, text, label)
    return found


def check_feature(text: str, label: str) -> list[str]:
    lines = text.splitlines()
    found = [] if FEATURE.search(text) else [f"{label}: no 'Feature:' line"]
    starts = [i for i, line in enumerate(lines) if SCENARIO.match(line)]
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        title = lines[start].strip()
        body = "\n".join(lines[start:end])
        if start == 0 or not TAG_LINE.match(lines[start - 1]):
            found.append(f"{label}: '{title}' lacks a '# [REQ-…-Fnn]' tag on the line before")
        found += [
            f"{label}: '{title}' lacks '{word}'"
            for word in STEP_WORDS
            if not re.search(rf"(?m)^\s*{word}\b", body)
        ]
    if not starts:
        found.append(f"{label}: no 'Scenario:' line")
    return found
