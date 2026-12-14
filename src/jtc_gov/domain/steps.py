import tomllib
from dataclasses import dataclass
from importlib import resources
from typing import Any, Final

CONFIG_NAME: Final = "steps.toml"


@dataclass(frozen=True)
class Item:
    id: str
    text: str


@dataclass(frozen=True)
class Step:
    name: str
    file: str
    items: tuple[Item, ...]


@dataclass(frozen=True)
class Small:
    declaration: str
    max_added_lines: int
    steps: tuple[str, ...]


@dataclass(frozen=True)
class StepsConfig:
    since: str
    section: str
    unknown: str
    steps: tuple[Step, ...]
    small: Small


def _str(table: dict[str, Any], key: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(key)
    return value


def _tables(table: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = table.get(key)
    if not isinstance(value, list) or not value or not all(isinstance(v, dict) for v in value):
        raise ValueError(key)
    return value


def _small(raw: dict[str, Any], names: set[str]) -> Small:
    table = raw.get("small")
    key = "small"
    if not isinstance(table, dict) or not table:
        raise ValueError(key)
    limit, steps = table.get("max_added_lines"), table.get("steps")
    if not isinstance(limit, int) or limit < 1:
        key = "max_added_lines"
        raise ValueError(key)
    if not isinstance(steps, list) or not steps or not set(steps) <= names:
        key = "steps"
        raise ValueError(key)
    return Small(_str(table, "declaration"), limit, tuple(steps))


def parse(text: str) -> StepsConfig:
    raw = tomllib.loads(text)
    steps = tuple(
        Step(
            _str(step, "name"),
            _str(step, "file"),
            tuple(Item(_str(i, "id"), _str(i, "text")) for i in _tables(step, "items")),
        )
        for step in _tables(raw, "steps")
    )
    return StepsConfig(
        _str(raw, "since"),
        _str(raw, "section"),
        _str(raw, "unknown"),
        steps,
        _small(raw, {s.name for s in steps}),
    )


def load() -> StepsConfig:
    return parse(resources.files("jtc_gov").joinpath(CONFIG_NAME).read_text(encoding="utf-8"))
