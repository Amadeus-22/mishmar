"""Orchestrate the suite: obtain each tool's JSON, map it through the adapter,
and merge everything into one Posture.

A tool's JSON comes from one of two places: a file it already wrote (`report`),
or running its command and reading stdout (`command`). Tools in the suite exit
non-zero when their own gate is breached, so a non-zero exit is expected and not
an error here — mishmar reads the JSON either way and applies its own policy. A
missing binary is a skip (the suite degrades); unparseable output is an error.
"""
from __future__ import annotations

import json
import subprocess

from . import adapters
from .config import Config, ToolEntry
from .model import Posture, ToolRun


class _ToolMissing(Exception):
    """The tool's command was not found on PATH."""


def _obtain(entry: ToolEntry) -> dict:
    """Return the tool's JSON as a dict, or raise."""
    if entry.report is not None:
        with open(entry.report, encoding="utf-8") as fh:
            return json.load(fh)
    try:
        proc = subprocess.run(
            entry.command or [],
            capture_output=True,
            text=True,
            timeout=600,
        )
    except FileNotFoundError as e:
        raise _ToolMissing(str(e)) from e
    out = proc.stdout.strip()
    if not out:
        raise ValueError(proc.stderr.strip() or "tool produced no output")
    return json.loads(out)


def run(config: Config) -> Posture:
    posture = Posture()
    for entry in config.tools:
        adapter = adapters.get(entry.name)
        if adapter is None:
            posture.tool_runs.append(
                ToolRun(entry.name, "error", error=f"no adapter for {entry.name!r}")
            )
            continue
        try:
            data = _obtain(entry)
        except _ToolMissing:
            posture.tool_runs.append(ToolRun(entry.name, "skipped", error="not installed"))
            continue
        except (OSError, ValueError, json.JSONDecodeError, subprocess.SubprocessError) as e:
            posture.tool_runs.append(ToolRun(entry.name, "error", error=str(e)))
            continue
        posture.tool_runs.append(ToolRun(entry.name, "ok", findings=adapter.parse(data)))
    return posture
