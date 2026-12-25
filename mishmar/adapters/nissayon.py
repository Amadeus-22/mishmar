"""Adapter for nissayon's JSON output — the offensive side of the suite.

nissayon emits {target, total, vulnerable, failed, findings:[{attack, check,
severity, passed, defense_id, detail, defense}]}. Only a finding whose defense
did NOT hold (passed == false) is a vulnerability; a held defense is not a
finding. The evidence becomes the title and the remediation becomes the detail,
so the merged view reads "what broke → how to fix it".
"""
from __future__ import annotations

from ..model import Finding, Severity
from .base import Adapter, register


class NissayonAdapter(Adapter):
    name = "nissayon"

    def parse(self, data: dict) -> list[Finding]:
        target = data.get("target", "")
        out: list[Finding] = []
        for f in data.get("findings") or []:
            if f.get("passed"):
                continue  # the defense held — not a finding
            out.append(
                Finding(
                    tool="nissayon",
                    source=f.get("attack", ""),
                    rule_id=f.get("check", ""),
                    severity=Severity.from_name(f.get("severity")),
                    title=f.get("detail") or f"{f.get('check', '')} vulnerable",
                    location=target,
                    detail=f.get("defense", ""),
                )
            )
        return out


register(NissayonAdapter())
