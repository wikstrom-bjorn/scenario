import unittest
from datetime import UTC, datetime

from scenario_core import (
    Assumption,
    AssumptionStatus,
    ClaimBasis,
    Consequence,
    Dependency,
    ExternalUpdate,
    InfluenceDirection,
    ProjectModelState,
    RiskAssessment,
    RiskStatus,
    UncertaintyType,
    Variable,
    build_decision_brief,
    challenge_assumption,
    compare_scenarios,
    create_baseline_scenario,
    record_external_update,
)


class PublicPermitDeskAcceptanceTest(unittest.TestCase):
    """Scenario model derived from jorgeortega/public-sector-ai-platform.

    Source state: d7fdedbb1e2cf3834d2ee7ea09b6873664e7d573.
    The source repository uses fictional cities and applications. Its
    workflow contains extraction, retrieval, eligibility, registry lookup,
    recommendation and human approval.
    """

    def setUp(self) -> None:
        self.project_state = ProjectModelState(
            project_id="public-permit-ai",
            state_id="permit-model-v1",
            version=1,
            assumptions=(
                Assumption(
                    "meaningful-human-review",
                    "A qualified reviewer meaningfully examines every AI recommendation.",
                ),
                Assumption(
                    "current-municipal-code",
                    "The municipal code used for retrieval is current and authoritative.",
                ),
                Assumption(
                    "reliable-registry",
                    "The business registry remains available and authoritative.",
                ),
            ),
            variables=(
                Variable("review_capacity", "Available reviewer capacity", "adequate"),
                Variable("rule_accuracy", "Applicable-rule accuracy", "high"),
                Variable("decision_consistency", "Decision consistency", "high"),
                Variable("processing_delay", "Applicant processing delay", "low"),
                Variable("registration_status", "Registry verification status", "verified"),
            ),
            consequences=(
                Consequence(
                    "appealability",
                    "Applicants can understand and challenge permit decisions.",
                    UncertaintyType.EPISTEMIC,
                ),
                Consequence(
                    "institutional_trust",
                    "Residents and businesses retain trust in permit decisions.",
                    UncertaintyType.SCENARIO,
                ),
                Consequence(
                    "unequal_burden",
                    "Errors or delays may burden some applicants more than others.",
                    UncertaintyType.EPISTEMIC,
                ),
            ),
            dependencies=(
                Dependency(
                    "review-to-capacity",
                    "meaningful-human-review",
                    "review_capacity",
                    "Human approval requires available reviewers to examine recommendations.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.MODEL_DERIVED,
                    uncertainty=UncertaintyType.MODEL,
                ),
                Dependency(
                    "capacity-to-appealability",
                    "review_capacity",
                    "appealability",
                    "Reviewer capacity supports reasoned and contestable decisions.",
                    claim_basis=ClaimBasis.EXPERT_ASSESSED,
                ),
                Dependency(
                    "capacity-to-delay",
                    "review_capacity",
                    "processing_delay",
                    "Insufficient reviewer capacity can increase applicant waiting time.",
                    InfluenceDirection.DECREASES,
                    claim_basis=ClaimBasis.EXPERT_ASSESSED,
                ),
                Dependency(
                    "delay-to-unequal-burden",
                    "processing_delay",
                    "unequal_burden",
                    "Applicants with less time or resources may bear more delay.",
                    InfluenceDirection.INCREASES,
                    conditions=("Applicants differ in resources available to wait.",),
                    claim_basis=ClaimBasis.HYPOTHETICAL,
                    uncertainty=UncertaintyType.EPISTEMIC,
                ),
                Dependency(
                    "code-to-rule-accuracy",
                    "current-municipal-code",
                    "rule_accuracy",
                    "Retrieval can only apply applicable rules when its corpus is current.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.MODEL_DERIVED,
                ),
                Dependency(
                    "registry-to-status",
                    "reliable-registry",
                    "registration_status",
                    "The workflow verifies business standing against the registry.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.EVIDENCE_SUPPORTED,
                    evidence_references=(
                        (
                            "https://github.com/jorgeortega/public-sector-ai-platform/"
                            "blob/d7fdedbb1e2cf3834d2ee7ea09b6873664e7d573/"
                            "src/permit/workflow.ts"
                        ),
                    ),
                ),
                Dependency(
                    "status-to-consistency",
                    "registration_status",
                    "decision_consistency",
                    "Verified status prevents the recommendation stage from relying on missing registration data.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.HYPOTHETICAL,
                ),
                Dependency(
                    "rules-to-consistency",
                    "rule_accuracy",
                    "decision_consistency",
                    "Consistent permit decisions require consistent application of current rules.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.EXPERT_ASSESSED,
                ),
                Dependency(
                    "consistency-to-trust",
                    "decision_consistency",
                    "institutional_trust",
                    "Reasoned and consistent treatment can support institutional trust.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.HYPOTHETICAL,
                    uncertainty=UncertaintyType.SCENARIO,
                ),
                Dependency(
                    "appealability-to-trust",
                    "appealability",
                    "institutional_trust",
                    "Contestable decisions can support perceived legitimacy.",
                    InfluenceDirection.INCREASES,
                    claim_basis=ClaimBasis.EXPERT_ASSESSED,
                ),
            ),
            risk_assessments=(
                RiskAssessment(
                    id="automated-review-risk",
                    description="Permit decisions may become practically unreviewable.",
                    related_entity_ids=("appealability", "institutional_trust"),
                    affected_groups=("permit applicants", "small businesses"),
                    status=RiskStatus.MITIGATED,
                    mitigation="Require a qualified human approval before a report is written.",
                ),
                RiskAssessment(
                    id="outdated-rule-risk",
                    description="An outdated rule corpus may produce incorrect recommendations.",
                    related_entity_ids=("rule_accuracy", "decision_consistency"),
                    affected_groups=("permit applicants", "municipal staff"),
                    status=RiskStatus.ACCEPTED,
                    residual_risk="Municipal codes require controlled updates and verification.",
                ),
                RiskAssessment(
                    id="registry-continuity-risk",
                    description="A registry outage may interrupt permit verification.",
                    related_entity_ids=("registration_status",),
                    affected_groups=("municipal staff", "permit applicants"),
                ),
            ),
        )
        self.baseline = create_baseline_scenario(
            self.project_state,
            scenario_id="permit-baseline",
            state_id="permit-baseline-v1",
        )

    def test_loss_of_meaningful_review_reopens_only_connected_risk(self) -> None:
        branch = challenge_assumption(
            self.baseline,
            self.project_state,
            operation_id="remove-meaningful-review",
            new_scenario_id="permit-without-review",
            new_state_id="permit-without-review-v1",
            assumption_id="meaningful-human-review",
            status=AssumptionStatus.INVALIDATED,
            title="Human approval becomes nominal rather than meaningful",
        )

        comparison = compare_scenarios(
            self.baseline, branch.state, self.project_state
        )

        self.assertEqual(
            branch.impact.affected_node_ids,
            (
                "review_capacity",
                "appealability",
                "processing_delay",
                "institutional_trust",
                "unequal_burden",
            ),
        )
        self.assertEqual(len(comparison.changed_assumptions), 1)
        self.assertEqual(
            comparison.changed_assumptions[0].alternative_status,
            AssumptionStatus.INVALIDATED,
        )

    def test_new_code_version_marks_cross_cutting_trust_risks_for_review(self) -> None:
        update = ExternalUpdate(
            id="port-alder-code-revision-2026",
            summary="The applicable municipal rules are revised.",
            source_reference="https://example.org/fictitious-municipal-code-revision",
            affected_entity_ids=("current-municipal-code",),
            recorded_at=datetime(2026, 11, 14, 9, 30, tzinfo=UTC),
        )

        result = record_external_update(
            self.project_state,
            update,
            new_state_id="permit-model-v2",
        )

        self.assertEqual(
            set(result.impact.affected_risk_ids),
            {"automated-review-risk", "outdated-rule-risk"},
        )
        self.assertNotIn("registry-continuity-risk", result.impact.affected_risk_ids)
        self.assertEqual(
            result.state.risk_assessments[1].status,
            RiskStatus.NEEDS_REVIEW,
        )
        self.assertEqual(
            result.state.risk_assessments[2].status,
            RiskStatus.UNASSESSED,
        )

    def test_original_case_remains_compatible_with_decision_brief(self) -> None:
        brief = build_decision_brief(
            self.project_state,
            "meaningful-human-review",
        )

        self.assertTrue(brief.ranked_paths)
        self.assertEqual(brief.prioritized_scenarios, ())
        self.assertEqual(brief.historical_assessments, ())
        self.assertEqual(brief.bisociation_assessments, ())


if __name__ == "__main__":
    unittest.main()
