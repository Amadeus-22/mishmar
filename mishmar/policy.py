"""One policy across the whole suite — the reason the layer exists.

shomer and galah each have their own gate, but a repo wants a single rule for
"fail the build". mishmar applies one floor to the merged findings, so the
answer is decided once, no matter how many tools reported.
"""
from __future__ import annotations

from dataclasses import dataclass

from .model import Finding, Severity


@dataclass
class Policy:
    """Fail when any finding is at least `fail_on` severe. `fail_on=None` never
    fails (report-only), the merged equivalent of each tool's "fail-on none"."""

    fail_on: Severity | None

    def breaches(self, findings: list[Finding]) -> list[Finding]:
        if self.fail_on is None:
            return []
        return [f for f in findings if f.severity >= self.fail_on]
