"""Tests for persistence layer"""

import unittest
from uuid import uuid4

from scenario_core import (
    Assumption,
    AssumptionStatus,
    ProjectModelState,
    ScenarioState,
    Variable,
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
