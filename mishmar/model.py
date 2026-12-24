"""The unified shape mishmar works in.

mishmar (Hebrew: *a guard post, a watch*) is the layer above the suite: shomer
watches the code, galah reveals the surface, and each already emits its own
normalized JSON. mishmar ingests all of them and merges everything into the one
shape here, so the policy and the report never learn which tool produced what —
the same orthogonality shomer and galah are built on, one level up.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum


class Severity(IntEnum):
    """Severity ordered least to most urgent, so comparisons are the gate.
    UNKNOWN sorts lowest; a tool that cannot classify never trips a policy."""

    UNKNOWN = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @property
    def label(self) -> str:
        return self.name.lower()

    @classmethod
    def from_name(cls, name: str | None) -> "Severity":
        """Read a severity name, case-insensitively; unknown/empty -> UNKNOWN."""
        if name:
            for s in cls:
                if s.label == name.strip().lower():
                    return s
        return cls.UNKNOWN


@dataclass
class Finding:
    """One finding, normalized across every tool. `tool` is which tool in the
    suite reported it (shomer, galah, …); `source` is the scanner or probe
    inside that tool (trivy, headers, …). `location` is a free-text anchor
    because a dependency, a secret and a missing header share no coordinate."""

    tool: str
    source: str
    rule_id: str
    severity: Severity
    title: str
    location: str = ""
    detail: str = ""


@dataclass
class ToolRun:
    """The outcome of invoking one tool: did it run, and what it found. A tool
    whose binary is absent is `skipped`, not `error`, so the run degrades."""

    name: str
    status: str  # "ok" | "skipped" | "error"
    error: str = ""
    findings: list[Finding] = field(default_factory=list)


@dataclass
class Posture:
    """The merged security posture: every tool run, all findings together."""

    tool_runs: list[ToolRun] = field(default_factory=list)

    @property
    def findings(self) -> list[Finding]:
        """All findings, most severe first (stable within a severity)."""
        out: list[Finding] = []
        for run in self.tool_runs:
            out.extend(run.findings)
        return sorted(out, key=lambda f: f.severity, reverse=True)

    @property
    def total(self) -> int:
        return sum(len(r.findings) for r in self.tool_runs)

    @property
    def counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for f in self.findings:
            counts[f.severity.label] = counts.get(f.severity.label, 0) + 1
        return counts

    @property
    def skipped(self) -> list[str]:
        return [r.name for r in self.tool_runs if r.status == "skipped"]

    @property
    def errored(self) -> dict[str, str]:
        return {r.name: r.error for r in self.tool_runs if r.status == "error"}
