import unittest

from scenario_core import (
    Assumption,
    AssumptionStatus,
    ClaimBasis,
    Consequence,
    Dependency,
    InfluenceDirection,
    ProjectModelState,
    UncertaintyType,
    Variable,
    challenge_assumption,
    compare_scenarios,
    create_baseline_scenario,
    modify_variable,
    replay_operation_chain,
)


class CoreCounterfactualAcceptanceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.project_state = ProjectModelState(
            project_id="public-service-ai",
            state_id="project-state-v1",
            version=1,
            assumptions=(
                Assumption(
                    id="human_oversight",
                    statement="Human oversight remains active.",
                ),
            ),
            variables=(
                Variable("competence", "Organisational competence", "high"),
                Variable("error_detection", "Error-detection capacity", "high"),
                Variable("reliability", "System reliability", "high"),
            ),
            consequences=(
                Consequence(
                    "institutional_trust",
                    "Trust in the institution may change.",
                    UncertaintyType.SCENARIO,
                ),
            ),
            dependencies=(
                Dependency(
                    "oversight_to_competence",
                    "human_oversight",
                    "competence",
                    "Active oversight gives staff regular practice evaluating system output.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.HYPOTHETICAL,
                    uncertainty=UncertaintyType.MODEL,
                ),
                Dependency(
                    "competence_to_detection",
                    "competence",
                    "error_detection",
                    "Staff competence supports their ability to detect system errors.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.EXPERT_ASSESSED,
                    uncertainty=UncertaintyType.EPISTEMIC,
                ),
                Dependency(
                    "detection_to_reliability",
                    "error_detection",
                    "reliability",
                    "Detecting errors enables the organisation to correct failures.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.MODEL_DERIVED,
                    uncertainty=UncertaintyType.MODEL,
                ),
                Dependency(
                    "reliability_to_trust",
                    "reliability",
                    "institutional_trust",
                    "Reliable service delivery can support institutional trust.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.HYPOTHETICAL,
                    uncertainty=UncertaintyType.SCENARIO,
                ),
            ),
        )
        self.baseline = create_baseline_scenario(
            self.project_state,
            scenario_id="baseline",
            state_id="baseline-state-v1",
        )

    def test_removing_oversight_creates_explainable_branch_and_preserves_baseline(
        self,
    ) -> None:
        result = challenge_assumption(
            self.baseline,
            self.project_state,
            operation_id="invalidate-oversight",
            new_scenario_id="no-oversight",
            new_state_id="no-oversight-state-v1",
            assumption_id="human_oversight",
            status=AssumptionStatus.INVALIDATED,
            title="Human oversight is withdrawn",
        )

        comparison = compare_scenarios(
            self.baseline, result.state, self.project_state
        )

        self.assertEqual(self.baseline.assumption_status_overrides, ())
        self.assertEqual(self.baseline.operation_history, ())
        self.assertEqual(
            self.project_state.assumptions[0].status, AssumptionStatus.ACTIVE
        )
        self.assertEqual(
            dict(result.state.assumption_status_overrides)["human_oversight"],
            AssumptionStatus.INVALIDATED,
        )
        self.assertEqual(
            result.impact.affected_node_ids,
            (
                "competence",
                "error_detection",
                "reliability",
                "institutional_trust",
            ),
        )
        for path in result.impact.paths:
            self.assertEqual(path.node_path[0], "human_oversight")
            self.assertEqual(path.node_path[-1], path.target_id)
            self.assertEqual(len(path.dependency_ids), len(path.explanations))
            self.assertTrue(all(path.explanations))
            self.assertTrue(
                all(dependency.uncertainty for dependency in path.dependencies)
            )
            self.assertTrue(
                all(dependency.claim_basis for dependency in path.dependencies)
            )

        self.assertEqual(len(comparison.changed_assumptions), 1)
        self.assertEqual(
            comparison.changed_assumptions[0].baseline_status,
            AssumptionStatus.ACTIVE,
        )
        self.assertEqual(
            comparison.changed_assumptions[0].alternative_status,
            AssumptionStatus.INVALIDATED,
        )
        self.assertEqual(comparison.changed_variables, ())

    def test_operation_history_replays_to_the_same_immutable_state(self) -> None:
        first = challenge_assumption(
            self.baseline,
            self.project_state,
            operation_id="invalidate-oversight",
            new_scenario_id="no-oversight",
            new_state_id="no-oversight-state-v1",
            assumption_id="human_oversight",
            status=AssumptionStatus.INVALIDATED,
        )
        second = modify_variable(
            first.state,
            self.project_state,
            operation_id="reduce-competence",
            new_scenario_id="no-oversight-low-competence",
            new_state_id="no-oversight-low-competence-v1",
            variable_id="competence",
            value="low",
        )

        replayed = replay_operation_chain(
            self.baseline,
            self.project_state,
            second.state.operation_history,
        )

        self.assertEqual(replayed, second.state)

    def test_variable_change_is_branch_local_and_comparable(self) -> None:
        result = modify_variable(
            self.baseline,
            self.project_state,
            operation_id="reduce-competence",
            new_scenario_id="low-competence",
            new_state_id="low-competence-state-v1",
            variable_id="competence",
            value="low",
        )

        comparison = compare_scenarios(
            self.baseline, result.state, self.project_state
        )

        self.assertEqual(self.baseline.variable_overrides, ())
        self.assertEqual(
            comparison.changed_variables[0].baseline_value, "high"
        )
        self.assertEqual(
            comparison.changed_variables[0].alternative_value, "low"
        )
        self.assertEqual(result.impact.affected_node_ids[0], "error_detection")


if __name__ == "__main__":
    unittest.main()
