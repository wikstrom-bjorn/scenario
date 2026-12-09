import unittest
from datetime import UTC, datetime
from types import MappingProxyType

from scenario_core import (
    Assumption,
    Bisociation,
    ClaimBasis,
    Dependency,
    FutureScenario,
    HistoricalEvent,
    ProjectModelState,
    ScenarioKind,
    ScoringWeights,
    TimeHorizon,
    UncertaintyType,
    Variable,
    assess_bisociation,
    assess_historical_transfer,
    assess_scenario_priority_sensitivity,
    build_decision_brief,
    prioritize_future_scenarios,
    rank_impact_paths,
    trace_impacts,
)


class DependencySeverityTest(unittest.TestCase):
    def test_severity_defaults_to_neutral_midpoint(self) -> None:
        dependency = Dependency(
            id="d", source_id="a", target_id="b", rationale="A rationale."
        )
        self.assertEqual(dependency.severity, 0.5)

    def test_severity_must_be_in_unit_interval(self) -> None:
        with self.assertRaisesRegex(ValueError, "severity"):
            Dependency(
                id="d",
                source_id="a",
                target_id="b",
                rationale="A rationale.",
                severity=1.5,
            )


class ScoringWeightsValidationTest(unittest.TestCase):
    def test_rejects_historical_weights_not_summing_to_one(self) -> None:
        with self.assertRaisesRegex(ValueError, "historical_weights must sum to 1.0"):
            ScoringWeights(
                historical_weights=MappingProxyType(
                    {"context": 0.5, "mechanism": 0.5, "organisation": 0.5, "technology": 0.5}
                )
            )

    def test_rejects_priority_weights_not_summing_to_one(self) -> None:
        with self.assertRaisesRegex(ValueError, "priority_weights must sum to 1.0"):
            ScoringWeights(
                priority_weights=MappingProxyType(
                    {
                        "confidence": 1.0,
                        "severity": 1.0,
                        "risk": 0.2,
                        "horizon": 0.2,
                        "action": 0.1,
                        "observability": 0.1,
                    }
                )
            )

    def test_default_weights_are_internally_consistent(self) -> None:
        # Constructing the default should not raise.
        ScoringWeights()


class ConfidenceSeveritySeparationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.project = ProjectModelState(
            project_id="p",
            state_id="p-v1",
            version=1,
            assumptions=(Assumption("a", "An assumption."),),
            variables=(Variable("b", "A variable", True),),
            dependencies=(
                Dependency(
                    id="a-to-b",
                    source_id="a",
                    target_id="b",
                    rationale="A affects B.",
                    claim_basis=ClaimBasis.HYPOTHETICAL,
                    uncertainty=UncertaintyType.MODEL,
                    severity=0.9,
                ),
            ),
        )

    def test_severity_is_independent_of_confidence(self) -> None:
        report = trace_impacts(self.project, "a")
        ranked = rank_impact_paths(report)
        self.assertEqual(len(ranked), 1)
        path = ranked[0]
        # Severity reflects the dependency's own severity value directly —
        # it must not be discounted by the (deliberately low) confidence
        # factors of a hypothetical, model-uncertain claim.
        self.assertEqual(path.severity_index, 0.9)
        # Confidence is low precisely because the claim is hypothetical.
        self.assertLess(path.confidence_index, 0.5)
        # The combined impact index is their product, not either alone.
        self.assertAlmostEqual(
            path.impact_index, path.confidence_index * path.severity_index
        )

    def test_impact_index_does_not_mistake_long_chains_for_low_severity(self) -> None:
        # A severe single-step claim should report high severity regardless
        # of how low its confidence is — the two must stay legible as
        # separate numbers, not collapse into one misleading "impact" figure.
        report = trace_impacts(self.project, "a")
        ranked = rank_impact_paths(report)[0]
        self.assertGreater(ranked.severity_index, ranked.impact_index)


class HistoricalAssessedFlagTest(unittest.TestCase):
    def test_explicit_scores_are_marked_assessed(self) -> None:
        event = HistoricalEvent(
            id="event",
            title="An event",
            occurred_at=datetime(2020, 1, 1, tzinfo=UTC),
            fact_summary="A documented fact.",
            source_references=("https://example.org/event",),
            mechanism="A mechanism.",
        )
        result = assess_historical_transfer(
            event,
            context_similarity=0.5,
            mechanism_similarity=0.5,
            organisational_similarity=0.5,
            technological_similarity=0.5,
            documented_difference=0.5,
        )
        self.assertTrue(result.assessed)

    def test_build_decision_brief_marks_defaulted_scores_as_unassessed(self) -> None:
        project = ProjectModelState(
            project_id="p",
            state_id="p-v1",
            version=1,
            assumptions=(Assumption("a", "An assumption."),),
            variables=(),
            dependencies=(),
            historical_events=(
                HistoricalEvent(
                    id="event",
                    title="An event",
                    occurred_at=datetime(2020, 1, 1, tzinfo=UTC),
                    fact_summary="A documented fact.",
                    source_references=("https://example.org/event",),
                    mechanism="A mechanism.",
                ),
            ),
        )
        brief = build_decision_brief(project, "a", historical_scores={})
        self.assertFalse(brief.historical_assessments[0].assessed)

        brief_assessed = build_decision_brief(
            project,
            "a",
            historical_scores={
                "event": {
                    "context_similarity": 0.8,
                    "mechanism_similarity": 0.8,
                    "organisational_similarity": 0.8,
                    "technological_similarity": 0.8,
                    "documented_difference": 0.1,
                }
            },
        )
        self.assertTrue(brief_assessed.historical_assessments[0].assessed)


class BisociationComponentScoresTest(unittest.TestCase):
    def test_component_scores_are_exposed_and_consistent_with_total(self) -> None:
        candidate = Bisociation(
            id="link",
            title="A candidate link",
            domain_a="A",
            concept_a="X",
            domain_b="B",
            concept_b="Y",
            mechanism="A plausible mechanism.",
            novelty=0.6,
            mechanism_plausibility=0.7,
            evidence_support=0.5,
            potential_impact=0.6,
            distance_without_bridge=0.3,
        )
        assessment = assess_bisociation(candidate)
        self.assertEqual(len(assessment.component_scores), 5)
        weights = ScoringWeights().bisociation_weights
        recomputed = sum(
            weights[name] * value for name, value in assessment.component_scores
        )
        self.assertAlmostEqual(recomputed, assessment.score)


class ScenarioPrioritySensitivityTest(unittest.TestCase):
    def test_sensitivity_is_deterministic(self) -> None:
        project = self._project_with_two_close_scenarios()
        first = assess_scenario_priority_sensitivity(project)
        second = assess_scenario_priority_sensitivity(project)
        self.assertEqual(first, second)

    def test_detects_unstable_rank_between_close_scenarios(self) -> None:
        project = self._project_with_two_close_scenarios()
        sensitivity = assess_scenario_priority_sensitivity(project)
        baseline = prioritize_future_scenarios(project)
        # The two scenarios are constructed to have close but distinct
        # baseline priority; at least one of them should flip rank under a
        # plausible weight perturbation given how close they are.
        self.assertEqual(len(baseline), 2)
        self.assertTrue(any(not item.rank_is_stable for item in sensitivity))

    def test_single_scenario_is_trivially_rank_stable(self) -> None:
        project = ProjectModelState(
            project_id="p",
            state_id="p-v1",
            version=1,
            assumptions=(Assumption("a", "An assumption."),),
            variables=(),
            dependencies=(),
            future_scenarios=(
                FutureScenario(
                    id="only-scenario",
                    title="Only scenario",
                    kind=ScenarioKind.IF,
                    premise="The assumption changes.",
                    expected_effect="Something changes.",
                    horizon=TimeHorizon.SIX_MONTHS,
                    related_entity_ids=("a",),
                ),
            ),
        )
        sensitivity = assess_scenario_priority_sensitivity(project)
        self.assertEqual(len(sensitivity), 1)
        self.assertTrue(sensitivity[0].rank_is_stable)

    @staticmethod
    def _project_with_two_close_scenarios() -> ProjectModelState:
        return ProjectModelState(
            project_id="p",
            state_id="p-v1",
            version=1,
            assumptions=(Assumption("a", "An assumption."),),
            variables=(Variable("b", "A variable", True),),
            dependencies=(
                Dependency(
                    id="a-to-b",
                    source_id="a",
                    target_id="b",
                    rationale="A affects B.",
                    claim_basis=ClaimBasis.MODEL_DERIVED,
                    uncertainty=UncertaintyType.MODEL,
                    severity=0.6,
                ),
            ),
            future_scenarios=(
                FutureScenario(
                    id="if-scenario",
                    title="Assumption fails (IF)",
                    kind=ScenarioKind.IF,
                    premise="The assumption no longer holds.",
                    expected_effect="B is affected.",
                    horizon=TimeHorizon.ONE_YEAR,
                    related_entity_ids=("a",),
                ),
                FutureScenario(
                    id="when-scenario",
                    title="Observable trigger crossed (WHEN)",
                    kind=ScenarioKind.WHEN,
                    premise="A measured signal crosses a threshold.",
                    expected_effect="B is affected.",
                    horizon=TimeHorizon.THREE_YEARS,
                    related_entity_ids=("a",),
                    trigger="Signal exceeds threshold.",
                ),
            ),
        )


if __name__ == "__main__":
    unittest.main()
