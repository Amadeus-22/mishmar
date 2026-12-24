"""Adapter for galah's JSON output.

galah emits {target, total, counts, failed, errors, findings:[{probe, check,
severity, title, target, detail}]}. The probe becomes the source and the check
becomes the rule id, so a galah finding reads like any other in the merged view.
"""
from __future__ import annotations

from ..model import Finding, Severity
from .base import Adapter, register


class GalahAdapter(Adapter):
    name = "galah"

    def parse(self, data: dict) -> list[Finding]:
        out: list[Finding] = []
        for f in data.get("findings") or []:
            out.append(
                Finding(
                    tool="galah",
                    source=f.get("probe", ""),
                    rule_id=f.get("check", ""),
                    severity=Severity.from_name(f.get("severity")),
                    title=f.get("title", ""),
                    location=f.get("target", ""),
                    detail=f.get("detail", ""),
                )
            )
        return out


register(GalahAdapter())
