import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from importlib import resources
from pathlib import Path

from scenario_core.cli import run_demo
from scenario_core.fria import (
    FriaElement,
    FriaRecord,
    assess_fria_currency,
    fria_report_to_dict,
    render_fria_report,
)
from scenario_core.loader import ProjectLoadError, load_fria_from_toml

DEMO = resources.files("scenario_core") / "demo" / "ekbacka_fria.toml"


def _demo_text() -> str:
    return DEMO.read_text(encoding="utf-8")


class FriaCurrencyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "demo.toml"
        self.path.write_text(_demo_text(), encoding="utf-8")
        self.project, self.record = load_fria_from_toml(self.path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_baseline_has_all_elements_current(self) -> None:
        report = assess_fria_currency(self.project, self.record)
        self.assertEqual([item.status for item in report.elements], ["current"] * 6)
        self.assertEqual(report.missing, ())

    def test_changed_capacity_flags_linked_elements_with_paths(self) -> None:
        report = assess_fria_currency(self.project, self.record, ["a_review_capacity"])
        self.assertEqual(report.review_required, ("a", "c", "d", "e", "f"))
        element_d = next(item for item in report.elements if item.element == "d")
        reason = element_d.reasons[0]
        self.assertEqual(reason.entity_id, "r_wrongful_delay")
        self.assertEqual(reason.path[0], "a_review_capacity")
        self.assertEqual(reason.path[-1], "c_wrongful_delay")
        self.assertIn("attached to c_wrongful_delay", reason.explanation)

    def test_unrelated_change_leaves_elements_current(self) -> None:
        report = assess_fria_currency(self.project, self.record, ["a_appeal_route_known"])
        # Only the appeal route, complaints and trust are downstream of this assumption.
        self.assertEqual(report.review_required, ("f",))

    def test_missing_element_is_reported(self) -> None:
        record = FriaRecord(
            self.record.system_name, self.record.deployer, self.record.intended_purpose,
            self.record.assessed_on, self.record.elements[:5],
        )
        report = assess_fria_currency(self.project, record)
        self.assertEqual(report.missing, ("f",))

    def test_template_items_follow_flagged_elements(self) -> None:
        report = assess_fria_currency(self.project, self.record, ["a_appeal_route_known"])
        flagged = [item.item for item in report.template_items if item.status == "review_required"]
        self.assertEqual(flagged, ["6.1", "6.2", "S.5"])
        capacity = assess_fria_currency(self.project, self.record, ["a_review_capacity"])
        current = [item.item for item in capacity.template_items if item.status == "current"]
        self.assertEqual(current, ["2.2"])

    def test_template_items_missing_when_element_missing(self) -> None:
        record = FriaRecord(
            self.record.system_name, self.record.deployer, self.record.intended_purpose,
            self.record.assessed_on, self.record.elements[:5],
        )
        report = assess_fria_currency(self.project, record)
        missing = {item.item for item in report.template_items if item.status == "missing"}
        self.assertEqual(missing, {"6.1", "6.2", "S.5"})

    def test_export_includes_template_version(self) -> None:
        data = fria_report_to_dict(assess_fria_currency(self.project, self.record))
        self.assertIn("16 November 2026", data["template"]["version"])
        self.assertEqual(len(data["template"]["items"]), 15)

    def test_unknown_changed_entity_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "must be an assumption"):
            assess_fria_currency(self.project, self.record, ["r_wrongful_delay"])

    def test_export_and_html_carry_disclaimer(self) -> None:
        report = assess_fria_currency(self.project, self.record, ["a_review_capacity"])
        data = fria_report_to_dict(report)
        self.assertIn("not a legal assessment", data["disclaimer"])
        self.assertEqual(len(data["elements"]), 6)
        html = render_fria_report(self.project, report)
        self.assertIn("5 of 6", html)
        self.assertIn("legal assessment", " ".join(html.split()))


class FriaValidationTests(unittest.TestCase):
    def test_element_letter_must_be_a_to_f(self) -> None:
        with self.assertRaisesRegex(ValueError, "Article 27"):
            FriaElement("g", "text", ("x",))

    def test_element_requires_model_links(self) -> None:
        with self.assertRaisesRegex(ValueError, "must name the model entities"):
            FriaElement("a", "text", ())

    def test_duplicate_elements_rejected(self) -> None:
        item = FriaElement("a", "text", ("x",))
        with self.assertRaisesRegex(ValueError, "only once"):
            FriaRecord("s", "d", "p", date(2026, 12, 10), (item, item))

    def test_loader_rejects_unknown_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.toml"
            path.write_text(_demo_text().replace(
                'based_on = ["v_flag_rate"]', 'based_on = ["no_such_entity"]'), encoding="utf-8")
            with self.assertRaisesRegex(ProjectLoadError, "no_such_entity"):
                load_fria_from_toml(path)

    def test_loader_keeps_review_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.toml"
            path.write_text(_demo_text().replace(
                'review_status = "approved"', 'review_status = "draft"'), encoding="utf-8")
            with self.assertRaisesRegex(ProjectLoadError, "draft requires human review"):
                load_fria_from_toml(path)


class FriaCliTests(unittest.TestCase):
    def test_demo_writes_reports_and_refuses_reuse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            run_demo(out)
            names = sorted(path.name for path in out.iterdir())
            self.assertEqual(names, [
                "decision-brief.html", "ekbacka_fria.toml", "fria-after-change.html",
                "fria-after-change.json", "fria-baseline.html",
            ])
            with self.assertRaisesRegex(ValueError, "not empty"):
                run_demo(out)

    def test_fria_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "p.toml"
            project.write_text(_demo_text(), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "scenario_core.cli", "fria", str(project),
                 "--changed", "a_model_version_fixed", "--output", str(Path(tmp) / "f.html"),
                 "--json", str(Path(tmp) / "f.json")],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("element(s) to review", result.stdout)
            data = json.loads((Path(tmp) / "f.json").read_text(encoding="utf-8"))
            self.assertEqual(data["changed_ids"], ["a_model_version_fixed"])


if __name__ == "__main__":
    unittest.main()
