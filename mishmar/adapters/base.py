"""The adapter seam. One adapter per tool translates that tool's native JSON
into the unified `Finding`. Adding a tool to the suite is one adapter file that
calls `register` — nothing else in mishmar changes (open/closed), the same rule
shomer and galah hold for their scanners and probes.
"""
from __future__ import annotations

from ..model import Finding


class Adapter:
    """Maps one tool's JSON (already a dict) to a list of unified Findings.
    Subclasses set `name` and implement `parse`; `parse` is a pure function, so
    it is tested with a fixture and never needs the tool installed."""

    name: str = ""

    def parse(self, data: dict) -> list[Finding]:  # pragma: no cover - interface
        raise NotImplementedError


_registry: dict[str, Adapter] = {}


def register(adapter: Adapter) -> None:
    _registry[adapter.name] = adapter


def get(name: str) -> Adapter | None:
    return _registry.get(name)


def names() -> list[str]:
    return sorted(_registry)
