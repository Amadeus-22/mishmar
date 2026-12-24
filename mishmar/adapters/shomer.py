"""Adapter for shomer's JSON summary.

shomer emits {target, total, counts, failed, skipped, errors, findings:[{scanner,
rule_id, severity, title, location, message}]}. We keep only the findings; the
merged policy and report recompute totals and pass/fail across all tools.
"""
from __future__ import annotations

from ..model import Finding, Severity
from .base import Adapter, register


class ShomerAdapter(Adapter):
    name = "shomer"

    def parse(self, data: dict) -> list[Finding]:
        out: list[Finding] = []
        for f in data.get("findings") or []:
            out.append(
                Finding(
                    tool="shomer",
                    source=f.get("scanner", ""),
                    rule_id=f.get("rule_id", ""),
                    severity=Severity.from_name(f.get("severity")),
                    title=f.get("title", ""),
                    location=f.get("location", ""),
                    detail=f.get("message", ""),
                )
            )
        return out


register(ShomerAdapter())
