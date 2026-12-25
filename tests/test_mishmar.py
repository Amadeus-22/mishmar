"""mishmar tests — stdlib unittest only (zero-dependency ethos). Every tool's
JSON is a fixture, so nothing here needs shomer or galah installed. Run with
`python -m unittest discover -s tests`."""
import json
import os
import sys
import tempfile
import unittest

# Make the package importable when tests run from the repo root.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mishmar import adapters, config, report, runner  # noqa: E402
from mishmar.model import Finding, Posture, Severity, ToolRun  # noqa: E402
from mishmar.policy import Policy  # noqa: E402

SHOMER_JSON = {
    "target": ".", "total": 2, "counts": {"critical": 1, "low": 1}, "failed": True,
    "findings": [
        {"scanner": "trivy", "rule_id": "CVE-1", "severity": "critical", "title": "vuln", "location": "go.mod", "message": "bad dep"},
        {"scanner": "gitleaks", "rule_id": "aws-key", "severity": "low", "title": "maybe key", "location": "a.go:5"},
    ],
}
GALAH_JSON = {
    "target": "https://x", "total": 1, "counts": {"medium": 1}, "failed": False,
    "findings": [
        {"probe": "headers", "check": "Strict-Transport-Security", "severity": "medium", "title": "no HSTS", "target": "https://x", "detail": ""},
    ],
}
NISSAYON_JSON = {
    "target": "http://localhost:3000", "total": 2, "vulnerable": 1, "failed": True,
    "findings": [
        {"attack": "sqli", "check": "login", "severity": "critical", "passed": False,
         "defense_id": "sqli", "detail": "payload bypassed login", "defense": "Use parameterized queries."},
        {"attack": "tls", "check": "protocol", "severity": "high", "passed": True,
         "defense_id": "weak_tls", "detail": "TLSv1.3", "defense": "Disable TLS < 1.2."},
    ],
}


class TestModel(unittest.TestCase):
    def test_severity_from_name(self):
        self.assertEqual(Severity.from_name("HIGH"), Severity.HIGH)
        self.assertEqual(Severity.from_name(""), Severity.UNKNOWN)
        self.assertEqual(Severity.from_name("bogus"), Severity.UNKNOWN)

    def test_posture_merges_and_sorts(self):
        p = Posture([
            ToolRun("galah", "ok", findings=adapters.get("galah").parse(GALAH_JSON)),
            ToolRun("shomer", "ok", findings=adapters.get("shomer").parse(SHOMER_JSON)),
        ])
        self.assertEqual(p.total, 3)
        # most severe first across both tools
        self.assertEqual([f.severity for f in p.findings][0], Severity.CRITICAL)
        self.assertEqual(p.counts, {"critical": 1, "medium": 1, "low": 1})


class TestAdapters(unittest.TestCase):
    def test_shomer_adapter_maps_fields(self):
        fs = adapters.get("shomer").parse(SHOMER_JSON)
        self.assertEqual(fs[0].tool, "shomer")
        self.assertEqual(fs[0].source, "trivy")
        self.assertEqual(fs[0].detail, "bad dep")

    def test_galah_adapter_maps_fields(self):
        f = adapters.get("galah").parse(GALAH_JSON)[0]
        self.assertEqual((f.tool, f.source, f.rule_id), ("galah", "headers", "Strict-Transport-Security"))
        self.assertEqual(f.location, "https://x")

    def test_nissayon_adapter_keeps_only_vulnerabilities(self):
        fs = adapters.get("nissayon").parse(NISSAYON_JSON)
        # The held defense (tls passed) is dropped; only the sqli vuln remains.
        self.assertEqual(len(fs), 1)
        self.assertEqual((fs[0].tool, fs[0].source, fs[0].severity), ("nissayon", "sqli", Severity.CRITICAL))
        self.assertIn("parameterized", fs[0].detail.lower())  # remediation carried
        self.assertEqual(fs[0].location, "http://localhost:3000")

    def test_registry(self):
        self.assertIn("shomer", adapters.names())
        self.assertIn("galah", adapters.names())
        self.assertIn("nissayon", adapters.names())
        self.assertIsNone(adapters.get("nope"))


class TestPolicy(unittest.TestCase):
    def setUp(self):
        self.findings = adapters.get("shomer").parse(SHOMER_JSON)

    def test_fail_on_high_catches_critical_not_low(self):
        b = Policy(Severity.HIGH).breaches(self.findings)
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0].severity, Severity.CRITICAL)

    def test_fail_on_none_never_breaches(self):
        self.assertEqual(Policy(None).breaches(self.findings), [])


class TestConfig(unittest.TestCase):
    def test_load_and_fail_on(self):
        c = config.load({
            "mishmar": {"fail_on": "medium"},
            "tools": [{"name": "shomer", "command": ["shomer"]}, {"name": "galah", "report": "g.json"}],
        })
        self.assertEqual(c.fail_on, Severity.MEDIUM)
        self.assertEqual([t.name for t in c.tools], ["shomer", "galah"])

    def test_fail_on_none(self):
        self.assertIsNone(config.load({"mishmar": {"fail_on": "none"}, "tools": []}).fail_on)

    def test_rejects_both_or_neither(self):
        with self.assertRaises(ValueError):
            config.load({"tools": [{"name": "x", "command": ["x"], "report": "y"}]})
        with self.assertRaises(ValueError):
            config.load({"tools": [{"name": "x"}]})


class TestRunner(unittest.TestCase):
    def test_run_reads_report_files_and_handles_missing_adapter(self):
        with tempfile.TemporaryDirectory() as d:
            sp = os.path.join(d, "shomer.json")
            gp = os.path.join(d, "galah.json")
            with open(sp, "w") as fh:
                json.dump(SHOMER_JSON, fh)
            with open(gp, "w") as fh:
                json.dump(GALAH_JSON, fh)
            c = config.Config(fail_on=Severity.HIGH, tools=[
                config.ToolEntry("shomer", report=sp),
                config.ToolEntry("galah", report=gp),
                config.ToolEntry("ghost", report=os.path.join(d, "none.json")),
            ])
            # ghost has an adapter? no -> error status
            c.tools[2] = config.ToolEntry("ghost", report=sp)  # file exists but no adapter
            posture = runner.run(c)
        statuses = {r.name: r.status for r in posture.tool_runs}
        self.assertEqual(statuses["shomer"], "ok")
        self.assertEqual(statuses["galah"], "ok")
        self.assertEqual(statuses["ghost"], "error")
        self.assertEqual(posture.total, 3)

    def test_missing_report_file_is_error(self):
        c = config.Config(fail_on=None, tools=[config.ToolEntry("shomer", report="/no/such.json")])
        posture = runner.run(c)
        self.assertEqual(posture.tool_runs[0].status, "error")


class TestReport(unittest.TestCase):
    def _posture(self):
        return Posture([
            ToolRun("shomer", "ok", findings=adapters.get("shomer").parse(SHOMER_JSON)),
            ToolRun("galah", "skipped", error="not installed"),
        ])

    def test_markdown_pass_fail_and_escaping(self):
        p = Posture([ToolRun("shomer", "ok", findings=[
            Finding("shomer", "trivy", "r", Severity.HIGH, "a|b", "x", "")])])
        md = report.to_markdown(p, failed=True)
        self.assertIn("FAIL", md)
        self.assertIn("a\\|b", md)

    def test_json_roundtrips_and_lists_tools(self):
        doc = json.loads(report.to_json(self._posture(), failed=True))
        self.assertEqual(doc["total"], 2)
        self.assertTrue(doc["failed"])
        names = {t["name"]: t["status"] for t in doc["tools"]}
        self.assertEqual(names, {"shomer": "ok", "galah": "skipped"})
        self.assertEqual(doc["findings"][0]["severity"], "critical")

    def test_text_shows_skip_and_result(self):
        txt = report.to_text(self._posture(), failed=False)
        self.assertIn("skipped: galah", txt)
        self.assertIn("RESULT: PASS", txt)


if __name__ == "__main__":
    unittest.main()
