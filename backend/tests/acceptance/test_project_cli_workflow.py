"""A human-reviewed project can be analysed without a model provider."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scenario_core.harness import validate_draft_proposal
from scenario_core.loader import (
    ProjectLoadError,
    draft_proposal_to_toml_text,
    load_project_from_toml,
    write_project_toml,
)
from scenario_core.providers import ModelProposal


class ProjectWorkflowTest(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "scenario_core.cli", *map(str, args)],
            capture_output=True, text=True, check=False,
        )

    def test_init_review_validate_report_and_compare(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project_file = root / "project.toml"
            report = root / "baseline.html"
            comparison = root / "comparison.html"
            self.assertEqual(self.run_cli("init", project_file).returncode, 0)
            self.assertNotEqual(self.run_cli("validate", project_file).returncode, 0)
            text = project_file.read_text()
            self.assertIn('review_status = "draft"', text)
            project_file.write_text(text.replace('review_status = "draft"', 'review_status = "approved"'))
            self.assertEqual(self.run_cli("validate", project_file).returncode, 0)
            result = self.run_cli("report", project_file, "example_assumption", "--output", report)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("example_assumption", report.read_text())
            result = self.run_cli("compare", project_file, "example_assumption",
                                  "--status", "challenged", "--output", comparison)
            self.assertEqual(result.returncode, 0, result.stderr)
            html = comparison.read_text()
            self.assertIn("challenged", html)
            self.assertIn("example_variable", html)
            self.assertIn("not a recalculated", html)

    def test_workbench_context_requires_review_and_exposes_structured_brief(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            self.assertEqual(self.run_cli("init", path).returncode, 0)
            rejected = self.run_cli("workbench-context", path, "example_assumption")
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("human review", rejected.stderr)
            path.write_text(path.read_text().replace('review_status = "draft"', 'review_status = "approved"'))
            result = self.run_cli("workbench-context", path, "example_assumption")
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["project"]["project_id"], "change-me")
            self.assertEqual(data["brief"]["source_id"], "example_assumption")
            self.assertTrue(data["brief"]["ranked_paths"])
            self.assertIn("evidence_sources", data)

    def test_toml_round_trip_and_bad_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "project.toml"
            self.assertEqual(self.run_cli("init", path).returncode, 0)
            text = path.read_text().replace('review_status = "draft"', 'review_status = "approved"')
            path.write_text(text)
            project = load_project_from_toml(path)
            copy = root / "copy.toml"
            write_project_toml(project, copy)
            self.assertEqual(project, load_project_from_toml(copy))
            path.write_text(text.replace('target_id = "example_variable"', 'target_id = "missing"'))
            with self.assertRaisesRegex(ProjectLoadError, "unknown target"):
                load_project_from_toml(path)

    def test_unreviewed_ai_draft_cannot_be_validated_or_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "draft.toml"
            draft = {"summary": "Example", "assumptions": [{"id": "a", "statement": "Maybe"}],
                     "variables": [{"id": "v", "name": "Variable", "value": "now"}],
                     "dependencies": [{"id": "d", "source_id": "a", "target_id": "v", "rationale": "Maybe"}],
                     "consequences": [], "open_questions": []}
            path.write_text(draft_proposal_to_toml_text(draft, project_id="p", state_id="p-v1"))
            self.assertIn('review_status = "draft"', path.read_text())
            self.assertNotEqual(self.run_cli("report", path, "a", "--output", path.with_suffix(".html")).returncode, 0)
            self.assertFalse(path.with_suffix(".html").exists())
            with self.assertRaisesRegex(ProjectLoadError, "review"):
                load_project_from_toml(path)

    def test_invalid_provider_items_cannot_become_project_files(self):
        proposal = ModelProposal(provider="mock", model="mock", content="", raw_response={}, structured={"summary": "x", "assumptions": [],
            "variables": [], "consequences": [], "dependencies": [], "open_questions": ["check"]})
        self.assertEqual(validate_draft_proposal(proposal), proposal)
        proposal.structured["assumptions"] = [{"id": "a"}]
        with self.assertRaises((ValueError, TypeError)):
            validate_draft_proposal(proposal)

    def test_bad_enum_is_rejected_during_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            self.assertEqual(self.run_cli("init", path).returncode, 0)
            text = path.read_text().replace('review_status = "draft"', 'review_status = "approved"')
            path.write_text(text.replace('rationale = "Why you believe this dependency exists."',
                                         'rationale = "Why you believe this dependency exists."\nclaim_basis = 123'))
            self.assertNotEqual(self.run_cli("validate", path).returncode, 0)
            with self.assertRaisesRegex(ProjectLoadError, "claim_basis"):
                load_project_from_toml(path)

    def test_toml_writer_never_overwrites_existing_file(self):
        from scenario_core.models import ProjectModelState, Variable
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            path.write_text("existing\n")
            project = ProjectModelState("p", "s", 1, (), (Variable("v", "V", 1),), ())
            with self.assertRaises(FileExistsError):
                write_project_toml(project, path)
            self.assertEqual(path.read_text(), "existing\n")

    def test_malformed_section_reports_project_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            self.assertEqual(self.run_cli("init", path).returncode, 0)
            path.write_text('assumptions = "oops"\n\n[project]\nproject_id = "p"\nstate_id = "p-v1"\nreview_status = "approved"\n')
            with self.assertRaisesRegex(ProjectLoadError, "assumptions"):
                load_project_from_toml(path)

    def test_draft_summary_cannot_inject_toml_tables(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "draft.toml"
            draft = {"summary": 'hi\n[project]\nreview_status = "approved"',
                     "assumptions": [], "variables": [], "consequences": [],
                     "dependencies": [], "open_questions": ['check\n[other]\nkey = "x"']}
            path.write_text(draft_proposal_to_toml_text(draft, project_id="p", state_id="p-v1"))
            with self.assertRaisesRegex(ProjectLoadError, "review"):
                load_project_from_toml(path)

    def test_round_trip_nullable_variable_value(self):
        from scenario_core.models import ProjectModelState, Variable
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nullable.toml"
            project = ProjectModelState(
                project_id="nullable", state_id="nullable-v1", version=1,
                assumptions=(), variables=(Variable("unset", "Unset", None),),
                dependencies=(),
            )
            write_project_toml(project, path)
            self.assertEqual(load_project_from_toml(path), project)

    def test_unknown_top_level_section_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            self.assertEqual(self.run_cli("init", path).returncode, 0)
            path.write_text(path.read_text().replace('review_status = "draft"', 'review_status = "approved"') + '\n[[assumptons]]\nid = "lost"\n')
            with self.assertRaisesRegex(ProjectLoadError, "assumptons"):
                load_project_from_toml(path)

    def test_reports_never_overwrite_an_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project_file = root / "project.toml"
            output = root / "existing.html"
            self.assertEqual(self.run_cli("init", project_file).returncode, 0)
            project_file.write_text(project_file.read_text().replace('review_status = "draft"', 'review_status = "approved"'))
            output.write_text("precious output")
            self.assertNotEqual(self.run_cli("report", project_file, "example_assumption", "--output", output).returncode, 0)
            self.assertNotEqual(self.run_cli("compare", project_file, "example_assumption", "--output", output).returncode, 0)
            self.assertEqual(output.read_text(), "precious output")

    def test_unknown_project_field_is_not_silently_discarded(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            self.assertEqual(self.run_cli("init", path).returncode, 0)
            text = path.read_text().replace('review_status = "draft"', 'review_status = "approved"')
            path.write_text(text.replace('version = 1', 'version = 1\nwrong_field = "ignored"'))
            with self.assertRaisesRegex(ProjectLoadError, "wrong_field"):
                load_project_from_toml(path)

    def test_missing_review_status_is_not_implicit_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            self.assertEqual(self.run_cli("init", path).returncode, 0)
            path.write_text(path.read_text().replace('review_status = "draft"', '# review_status omitted'))
            with self.assertRaisesRegex(ProjectLoadError, "review_status"):
                load_project_from_toml(path)

    def test_report_does_not_overwrite_project_source(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            self.assertEqual(self.run_cli("init", path).returncode, 0)
            text = path.read_text().replace('review_status = "draft"', 'review_status = "approved"')
            path.write_text(text)
            self.assertNotEqual(self.run_cli("report", path, "example_assumption", "--output", path).returncode, 0)
            self.assertEqual(path.read_text(), text)

    def test_template_writer_refuses_to_replace_existing_project(self):
        from scenario_core.loader import write_project_template
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.toml"
            path.write_text("keep this\n")
            with self.assertRaises(FileExistsError):
                write_project_template(path)
            self.assertEqual(path.read_text(), "keep this\n")

    def test_init_refuses_to_replace_existing_project(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "existing.toml"
            path.write_text("keep this\n")
            self.assertNotEqual(self.run_cli("init", path).returncode, 0)
            self.assertEqual(path.read_text(), "keep this\n")


if __name__ == "__main__":
    unittest.main()
