"""The public AIA #1124 pilot stays exploratory and reproducible."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CASE = Path(__file__).resolve().parents[3] / "examples" / "aia_issue_1124"


class ExternalIssuePilotTest(unittest.TestCase):
    def test_unreviewed_external_model_cannot_be_reported(self):
        project = CASE / "project-draft.toml"
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "unreviewed.html"
            result = subprocess.run(
                [sys.executable, "-m", "scenario_core.cli", "report", str(project),
                 "presence_equals_applicability", "--output", str(report)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("draft requires human review", result.stderr)
            self.assertFalse(report.exists())

    def test_exploratory_core_trace_records_paths_and_challenge_not_forecast(self):
        result = subprocess.run(
            [sys.executable, str(CASE / "trace.py")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["review_status"], "draft")
        self.assertIn("not causality", output["warning"])
        applicability = output["traces"]["presence_equals_applicability"]
        self.assertIn("false_missing_alert", applicability["reachable_targets"])
        self.assertIn("unqualified_impact_level", applicability["reachable_targets"])
        self.assertEqual(applicability["status_change"], {"from": "active", "to": "challenged"})
        self.assertIn("silent_missing_item", output["traces"]["answered_only_review_suffices"]["reachable_targets"])
        self.assertNotIn("probability", output)


if __name__ == "__main__":
    unittest.main()
