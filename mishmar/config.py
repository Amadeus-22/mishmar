"""Declarative config: which tools to run and the one policy. TOML is read with
the stdlib `tomllib` (Python 3.11+), so mishmar stays dependency-free.

Example (examples/mishmar.toml):

    [mishmar]
    fail_on = "high"          # low|medium|high|critical|none

    [[tools]]
    name = "shomer"
    command = ["shomer", "-target", ".", "-format", "json"]

    [[tools]]
    name = "galah"
    report = "galah.json"     # read a pre-generated report instead of running

A tool entry has exactly one of `command` (run it, read JSON from stdout) or
`report` (read JSON from a file).
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass

from .model import Severity


@dataclass
class ToolEntry:
    name: str
    command: list[str] | None = None
    report: str | None = None


@dataclass
class Config:
    fail_on: Severity | None
    tools: list[ToolEntry]


def _parse_fail_on(value: str) -> Severity | None:
    if value.strip().lower() == "none":
        return None
    return Severity.from_name(value)


def load(data: dict) -> Config:
    """Build a Config from an already-parsed TOML dict. Raises ValueError on a
    malformed entry so a bad config fails loudly, not silently."""
    section = data.get("mishmar", {})
    fail_on = _parse_fail_on(section.get("fail_on", "high"))

    tools: list[ToolEntry] = []
    for i, entry in enumerate(data.get("tools", [])):
        name = entry.get("name")
        if not name:
            raise ValueError(f"tools[{i}] is missing a name")
        command = entry.get("command")
        report = entry.get("report")
        if bool(command) == bool(report):
            raise ValueError(f"tool {name!r} needs exactly one of command or report")
        tools.append(ToolEntry(name=name, command=command, report=report))
    return Config(fail_on=fail_on, tools=tools)


def load_file(path: str) -> Config:
    with open(path, "rb") as fh:
        return load(tomllib.load(fh))
