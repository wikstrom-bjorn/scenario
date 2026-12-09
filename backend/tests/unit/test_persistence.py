"""Tests for persistence layer"""

import json
import sqlite3
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from scenario_core import (
    Assumption,
    AssumptionStatus,
    Bisociation,
    Dependency,
    EvidenceKind,
    EvidenceSource,
    ExternalUpdate,
    FutureScenario,
    ProjectModelState,
    ScenarioKind,
    ScenarioState,
    TimeHorizon,
    Variable,
    challenge_assumption,
    create_baseline_scenario,
)
from scenario_core.persistence import ScenarioRepository


class PersistenceTest(unittest.TestCase):
    """Test persistence layer for project models and scenarios"""

    def setUp(self) -> None:
        """Create in-memory repository for each test"""
        self.repo = ScenarioRepository("sqlite:///:memory:")
        self.sample_project_state = ProjectModelState(
            project_id="test-project",
            state_id="state-v1",
            version=1,
            assumptions=(
                Assumption(
                    id="assumption_1",
                    statement="Test assumption",
                    status=AssumptionStatus.ACTIVE,
                ),
            ),
            variables=(Variable("var_1", "Test variable", "value_1"),),
            consequences=(),
            dependencies=(),
            risk_assessments=(),
        )

    def tearDown(self) -> None:
        """Close repository connection"""
        self.repo.close()

    def test_save_and_load_project_model(self) -> None:
        """Test that we can save and load a ProjectModelState"""
        # Save
        record_id = self.repo.save_project_model(self.sample_project_state)
        self.assertIsNotNone(record_id)

        # Load
        loaded = self.repo.load_project_model(self.sample_project_state.project_id)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.project_id, self.sample_project_state.project_id)
        self.assertEqual(loaded.state_id, self.sample_project_state.state_id)
        self.assertEqual(loaded.version, self.sample_project_state.version)
        self.assertEqual(len(loaded.assumptions), 1)

    def test_dependency_severity_round_trips(self) -> None:
        """Dependency.severity (added alongside claim_basis/uncertainty) must
        survive a save/load cycle like the other scoring-relevant fields."""
        project = ProjectModelState(
            project_id="severity-project",
            state_id="severity-v1",
            version=1,
            assumptions=(Assumption("a", "An assumption."),),
            variables=(Variable("b", "A variable", True),),
            dependencies=(
                Dependency(
                    id="d",
                    source_id="a",
                    target_id="b",
                    rationale="A rationale.",
                    severity=0.83,
                ),
            ),
        )
        self.repo.save_project_model(project)
        loaded = self.repo.load_project_model("severity-project")
        self.assertEqual(loaded.dependencies[0].severity, 0.83)

    def test_legacy_dependency_json_without_severity_defaults_safely(self) -> None:
        """Project models saved before `severity` existed have no such key in
        their stored dependency JSON. Loading them must not fail, and must
        default to the neutral midpoint rather than silently invent a
        confident-looking severity value."""
        legacy_json = json.dumps(
            {
                "project_id": "legacy-project",
                "state_id": "legacy-v1",
                "version": 1,
                "assumptions": [{"id": "a", "statement": "An assumption."}],
                "variables": [{"id": "b", "name": "B", "value": True}],
                "dependencies": [
                    {
                        "id": "d",
                        "source_id": "a",
                        "target_id": "b",
                        "rationale": "A rationale.",
                        "direction": "unknown",
                        "claim_basis": "hypothetical",
                        "uncertainty": "model",
                    }
                ],
            }
        )
        restored = ScenarioRepository._deserialize_project(legacy_json)
        self.assertEqual(restored.dependencies[0].severity, 0.5)

    def test_save_and_load_by_state_id(self) -> None:
        """Test loading a specific version by state_id"""
        self.repo.save_project_model(self.sample_project_state)

        loaded = self.repo.load_project_model_by_state_id(
            self.sample_project_state.state_id
        )
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.state_id, self.sample_project_state.state_id)

    def test_multiple_versions_of_same_project(self) -> None:
        """Test that we can save multiple versions of the same project"""
        # Save v1
        v1 = self.sample_project_state
        self.repo.save_project_model(v1)

        # Create v2 (new version)
        v2 = ProjectModelState(
            project_id=v1.project_id,
            state_id="state-v2",
            version=2,
            assumptions=(
                Assumption(
                    id="assumption_1",
                    statement="Updated assumption",
                    status=AssumptionStatus.CHALLENGED,
                ),
            ),
            variables=v1.variables,
            consequences=v1.consequences,
            dependencies=v1.dependencies,
            risk_assessments=v1.risk_assessments,
        )
        self.repo.save_project_model(v2)

        # Load latest (should be v2)
        latest = self.repo.load_project_model(v1.project_id)
        self.assertEqual(latest.state_id, v2.state_id)
        self.assertEqual(latest.version, 2)

        # List all versions
        all_versions = self.repo.list_project_states(v1.project_id)
        self.assertEqual(len(all_versions), 2)
        self.assertEqual(all_versions[0].state_id, v2.state_id)  # Latest first
        self.assertEqual(all_versions[1].state_id, v1.state_id)

    def test_save_and_load_scenario(self) -> None:
        """Test saving and loading a ScenarioState (scenario branch)"""
        # First save the project model
        self.repo.save_project_model(self.sample_project_state)

        # Create a scenario branch
        scenario = ScenarioState(
            scenario_id="scenario-1",
            state_id="scenario-state-v1",
            title="Test Branch",
            project_state_id=self.sample_project_state.state_id,
            parent_state_id=None,
            version=1,
        )

        # Save scenario
        record_id = self.repo.save_scenario(scenario)
        self.assertIsNotNone(record_id)

        # Load scenario
        loaded = self.repo.load_scenario(scenario.scenario_id)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.scenario_id, scenario.scenario_id)
        self.assertEqual(loaded.title, scenario.title)
        self.assertEqual(loaded.project_state_id, self.sample_project_state.state_id)

    def test_full_scenario_round_trip_preserves_operations_and_enums(self) -> None:
        self.repo.save_project_model(self.sample_project_state)
        baseline = create_baseline_scenario(
            self.sample_project_state,
            scenario_id="baseline",
            state_id="baseline-state",
        )
        branch = challenge_assumption(
            baseline,
            self.sample_project_state,
            operation_id="challenge-oversight",
            new_scenario_id="challenged",
            new_state_id="challenged-state",
            assumption_id="assumption_1",
            status=AssumptionStatus.CHALLENGED,
        )
        self.repo.save_scenario(branch.state)

        loaded = self.repo.load_scenario("challenged")

        self.assertEqual(loaded, branch.state)
        self.assertIsInstance(
            dict(loaded.assumption_status_overrides)["assumption_1"],
            AssumptionStatus,
        )
        self.assertIsInstance(
            loaded.operation_history[0].command.new_assumption_status,
            AssumptionStatus,
        )

    def test_project_round_trip_preserves_external_update_timestamp(self) -> None:
        recorded_at = datetime(2026, 11, 13, 17, 3, 25, tzinfo=UTC)
        state = ProjectModelState(
            project_id=self.sample_project_state.project_id,
            state_id="state-with-update",
            version=2,
            assumptions=self.sample_project_state.assumptions,
            variables=self.sample_project_state.variables,
            dependencies=self.sample_project_state.dependencies,
            consequences=self.sample_project_state.consequences,
            risk_assessments=self.sample_project_state.risk_assessments,
            external_updates=(
                ExternalUpdate(
                    id="municipal-code-update",
                    summary="The applicable municipal code changed.",
                    source_reference="https://example.org/code-change",
                    affected_entity_ids=("assumption_1",),
                    recorded_at=recorded_at,
                ),
            ),
        )
        self.repo.save_project_model(state)

        loaded = self.repo.load_project_model_by_state_id("state-with-update")

        self.assertEqual(loaded, state)
        self.assertEqual(loaded.external_updates[0].recorded_at, recorded_at)

    def test_project_round_trip_preserves_research_and_future_layers(self) -> None:
        recorded_at = datetime(2026, 12, 9, 9, 0, tzinfo=UTC)
        state = ProjectModelState(
            project_id="advanced-project",
            state_id="advanced-state-v1",
            version=1,
            assumptions=(Assumption("a", "An evidence-linked assumption."),),
            variables=(),
            dependencies=(),
            evidence_sources=(
                EvidenceSource(
                    id="study",
                    title="Relevant empirical study",
                    source_reference="https://example.org/study",
                    kind=EvidenceKind.EMPIRICAL_STUDY,
                    summary="A study supports the assumption.",
                    published_at=recorded_at,
                    retrieved_at=recorded_at,
                    supports_entity_ids=("a",),
                ),
            ),
            future_scenarios=(
                FutureScenario(
                    id="if-a-changes",
                    title="The assumption changes",
                    kind=ScenarioKind.IF,
                    premise="The assumption no longer holds.",
                    expected_effect="Connected analysis requires review.",
                    horizon=TimeHorizon.ONE_YEAR,
                    related_entity_ids=("a",),
                ),
            ),
            bisociations=(
                Bisociation(
                    id="cross-domain",
                    title="Cross-domain mechanism",
                    domain_a="Technology",
                    concept_a="Automation",
                    domain_b="Sociology",
                    concept_b="Professional learning",
                    mechanism="Automation changes opportunities for repeated judgement.",
                    novelty=0.7,
                    mechanism_plausibility=0.8,
                    evidence_support=0.5,
                    potential_impact=0.7,
                    distance_without_bridge=0.6,
                    related_entity_ids=("a",),
                ),
            ),
        )
        self.repo.save_project_model(state)

        loaded = self.repo.load_project_model("advanced-project")

        self.assertEqual(loaded, state)

    def test_list_scenarios_for_project(self) -> None:
        """Test listing all scenarios for a project"""
        # Save project
        self.repo.save_project_model(self.sample_project_state)

        # Create and save 3 scenario branches
        scenarios = []
        for i in range(3):
            scenario = ScenarioState(
                scenario_id=f"scenario-{i}",
                state_id=f"scenario-state-{i}",
                title=f"Branch {i}",
                project_state_id=self.sample_project_state.state_id,
                parent_state_id=None,
                version=1,
            )
            self.repo.save_scenario(scenario)
            scenarios.append(scenario)

        # List scenarios
        listed = self.repo.list_scenarios(self.sample_project_state.project_id)
        self.assertEqual(len(listed), 3)
        scenario_ids = {s.scenario_id for s in listed}
        for scenario in scenarios:
            self.assertIn(scenario.scenario_id, scenario_ids)

    def test_save_and_retrieve_operations(self) -> None:
        """Test recording and retrieving operations (for replay)"""
        # Save project and scenario
        self.repo.save_project_model(self.sample_project_state)

        scenario = ScenarioState(
            scenario_id="scenario-1",
            state_id="scenario-state-v1",
            title="Test",
            project_state_id=self.sample_project_state.state_id,
            parent_state_id=None,
            version=1,
        )
        self.repo.save_scenario(scenario)

        # Record some operations
        op1_data = {"assumption_id": "assumption_1", "new_status": "challenged"}
        op1_id = self.repo.save_operation(
            scenario.scenario_id, "challenge_assumption", op1_data
        )
        self.assertIsNotNone(op1_id)

        op2_data = {"variable_id": "var_1", "new_value": "value_2"}
        op2_id = self.repo.save_operation(
            scenario.scenario_id, "modify_variable", op2_data
        )
        self.assertIsNotNone(op2_id)

        # Retrieve operations (should be in order)
        ops = self.repo.get_scenario_operations(scenario.scenario_id)
        self.assertEqual(len(ops), 2)
        self.assertEqual(ops[0][0], "challenge_assumption")
        self.assertEqual(ops[0][1], op1_data)
        self.assertEqual(ops[1][0], "modify_variable")
        self.assertEqual(ops[1][1], op2_data)

    def test_operations_remain_visible_across_scenario_versions(self) -> None:
        self.repo.save_project_model(self.sample_project_state)
        for version in (1, 2):
            self.repo.save_scenario(
                ScenarioState(
                    scenario_id="scenario-chain",
                    state_id=f"scenario-chain-v{version}",
                    title=f"Version {version}",
                    project_state_id=self.sample_project_state.state_id,
                    parent_state_id=(
                        None if version == 1 else "scenario-chain-v1"
                    ),
                    version=version,
                )
            )
            self.repo.save_operation(
                "scenario-chain",
                "test-operation",
                {"version": version},
            )

        operations = self.repo.get_scenario_operations("scenario-chain")

        self.assertEqual(
            operations,
            [
                ("test-operation", {"version": 1}),
                ("test-operation", {"version": 2}),
            ],
        )

    def test_migrates_legacy_unique_scenario_id_constraint(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            database = Path(temporary_directory) / "legacy.db"
            connection = sqlite3.connect(database)
            connection.executescript(
                """
                CREATE TABLE scenarios (
                    id VARCHAR(255) NOT NULL PRIMARY KEY,
                    scenario_id VARCHAR(255) NOT NULL UNIQUE,
                    state_id VARCHAR(255) NOT NULL UNIQUE,
                    project_id VARCHAR(255) NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    data TEXT NOT NULL,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME
                );
                """
            )
            connection.close()

            repository = ScenarioRepository(f"sqlite:///{database}")
            try:
                repository.save_project_model(self.sample_project_state)
                for version in (1, 2):
                    repository.save_scenario(
                        ScenarioState(
                            scenario_id="migrated-scenario",
                            state_id=f"migrated-state-{version}",
                            title=f"Version {version}",
                            project_state_id=self.sample_project_state.state_id,
                            parent_state_id=(
                                None
                                if version == 1
                                else "migrated-state-1"
                            ),
                            version=version,
                        )
                    )

                self.assertEqual(
                    repository.load_scenario("migrated-scenario").version,
                    2,
                )
            finally:
                repository.close()

    def test_nonexistent_project_returns_none(self) -> None:
        """Test that loading a nonexistent project returns None"""
        loaded = self.repo.load_project_model("nonexistent-project")
        self.assertIsNone(loaded)

    def test_nonexistent_scenario_returns_none(self) -> None:
        """Test that loading a nonexistent scenario returns None"""
        loaded = self.repo.load_scenario("nonexistent-scenario")
        self.assertIsNone(loaded)

    def test_save_with_audit_log(self) -> None:
        """Test that audit log entries are created when saving"""
        actor = "test-user"
        self.repo.save_project_model(self.sample_project_state, actor=actor)

        # We can't directly query audit logs in this simple API,
        # but we verify that save completes without error
        # (In production, we would have an audit_log query method)
        loaded = self.repo.load_project_model(self.sample_project_state.project_id)
        self.assertIsNotNone(loaded)


if __name__ == "__main__":
    unittest.main()
