import unittest
from datetime import UTC, datetime

from scenario_core import (
    ApprovalStatus,
    Assumption,
    Bisociation,
    ChangeSignal,
    ClaimBasis,
    Consequence,
    Dependency,
    EvidenceKind,
    EvidenceSource,
    FutureScenario,
    HistoricalEvent,
    ProjectModelState,
    ResponseAction,
    RiskAssessment,
    ScenarioKind,
    TimeHorizon,
    UncertaintyType,
    Variable,
    assess_bisociation,
    assess_evidence,
    assess_historical_transfer,
    build_decision_brief,
    prioritize_future_scenarios,
    render_decision_report,
)


class AdvancedModelComparisonTest(unittest.TestCase):
    def test_citizen_triage_case_produces_decision_ready_brief(self) -> None:
        source_url = (
            "https://github.com/jchauhan009/Government-Public-Sector---AI-Driven-"
            "Citizen-Grievance-Sentiment-Analysis-System"
        )
        recorded = datetime(2026, 12, 9, 9, 0, tzinfo=UTC)
        project = ProjectModelState(
            project_id="citizen-grievance-triage",
            state_id="grievance-model-v1",
            version=1,
            assumptions=(
                Assumption(
                    "language_coverage",
                    "The language and writing styles used by citizens are represented in the model.",
                ),
                Assumption(
                    "human_escalation",
                    "Uncertain or sensitive cases receive meaningful human review.",
                ),
            ),
            variables=(
                Variable("classification_accuracy", "Routing accuracy", "high"),
                Variable("review_capacity", "Human-review capacity", "limited"),
                Variable("response_delay", "Response delay", "low"),
            ),
            consequences=(
                Consequence(
                    "service_access",
                    "Citizens reach the responsible service in a reasonable time.",
                    UncertaintyType.EPISTEMIC,
                ),
                Consequence(
                    "institutional_trust",
                    "Citizens retain trust in the complaint process.",
                    UncertaintyType.SCENARIO,
                ),
            ),
            dependencies=(
                Dependency(
                    "language-to-accuracy",
                    "language_coverage",
                    "classification_accuracy",
                    "Represented language patterns support correct department routing.",
                    claim_basis=ClaimBasis.EVIDENCE_SUPPORTED,
                    evidence_references=(source_url,),
                ),
                Dependency(
                    "accuracy-to-delay",
                    "classification_accuracy",
                    "response_delay",
                    "Correct routing reduces avoidable transfers and delays.",
                    claim_basis=ClaimBasis.EXPERT_ASSESSED,
                ),
                Dependency(
                    "delay-to-access",
                    "response_delay",
                    "service_access",
                    "Long processing delays can obstruct access to the intended service.",
                    claim_basis=ClaimBasis.HYPOTHETICAL,
                ),
                Dependency(
                    "review-to-delay",
                    "human_escalation",
                    "response_delay",
                    "A bounded human escalation process can increase or decrease delay.",
                    claim_basis=ClaimBasis.MODEL_DERIVED,
                ),
                Dependency(
                    "access-to-trust",
                    "service_access",
                    "institutional_trust",
                    "Accessible complaint handling supports institutional trust.",
                    claim_basis=ClaimBasis.EXPERT_ASSESSED,
                ),
            ),
            risk_assessments=(
                RiskAssessment(
                    id="unequal-access-risk",
                    description="Language groups may receive slower or incorrect routing.",
                    related_entity_ids=("classification_accuracy", "service_access"),
                    affected_groups=("citizens with minority languages",),
                ),
                RiskAssessment(
                    id="automation-bias-risk",
                    description="Reviewers may rely on model output without independent examination.",
                    related_entity_ids=("response_delay", "institutional_trust"),
                    affected_groups=("complainants", "case workers"),
                ),
            ),
            evidence_sources=(
                EvidenceSource(
                    id="public-triage-implementation",
                    title="AI-driven citizen grievance sentiment analysis system",
                    source_reference=source_url,
                    kind=EvidenceKind.OFFICIAL_REPORT,
                    summary="An open implementation proposes automated grievance classification, routing and sentiment analysis.",
                    published_at=recorded,
                    retrieved_at=recorded,
                    supports_entity_ids=("language_coverage",),
                    relevance=0.7,
                    reliability=0.6,
                    methodological_quality=0.4,
                ),
                EvidenceSource(
                    id="manual-review-requirement",
                    title="Scenario validation finding",
                    source_reference="internal://scenario-validation/requirements",
                    kind=EvidenceKind.EXPERT_ASSESSMENT,
                    summary="A synthetic expert assessment argues that uncertain cases require meaningful escalation.",
                    published_at=recorded,
                    retrieved_at=recorded,
                    supports_entity_ids=("human_escalation",),
                    relevance=0.9,
                    reliability=0.7,
                    methodological_quality=0.5,
                ),
            ),
            change_signals=(
                ChangeSignal(
                    id="routing-reversal-signal",
                    description="Manual routing corrections exceed the agreed threshold.",
                    related_entity_ids=("classification_accuracy",),
                    source_evidence_ids=("public-triage-implementation",),
                    observed_at=recorded,
                ),
            ),
            response_actions=(
                ResponseAction(
                    id="audit-language-routing",
                    description="Audit routing outcomes by language group and complaint type.",
                    responsible_role="Service owner",
                    trigger="Manual routing corrections exceed 5 percent.",
                    related_entity_ids=("classification_accuracy", "service_access"),
                    indicator="Correction rate by language group",
                    horizon=TimeHorizon.SIX_MONTHS,
                ),
            ),
            future_scenarios=(
                FutureScenario(
                    id="language-coverage-fails",
                    title="Citizen language patterns differ from training data",
                    kind=ScenarioKind.IF,
                    premise="A material citizen group uses language absent from model evaluation.",
                    expected_effect="Misrouting and delayed access increase for that group.",
                    horizon=TimeHorizon.SIX_MONTHS,
                    related_entity_ids=("language_coverage",),
                    action_ids=("audit-language-routing",),
                ),
                FutureScenario(
                    id="correction-threshold-crossed",
                    title="Routing correction threshold is crossed",
                    kind=ScenarioKind.WHEN,
                    premise="Measured manual corrections exceed the operational threshold.",
                    expected_effect="Language coverage and human review need immediate reassessment.",
                    horizon=TimeHorizon.IMMEDIATE,
                    related_entity_ids=("classification_accuracy",),
                    trigger="Routing correction rate exceeds 5 percent.",
                    action_ids=("audit-language-routing",),
                ),
            ),
            historical_events=(
                HistoricalEvent(
                    id="synthetic-routing-retrospective",
                    title="Synthetic retrospective: delayed referral in a prior triage process",
                    occurred_at=datetime(2025, 6, 1, 12, 0, tzinfo=UTC),
                    fact_summary="A simulated prior exercise found that repeated transfers delayed resolution.",
                    source_references=("internal://scenario-validation/synthetic-case",),
                    mechanism="Incorrect initial routing creates repeated organisational transfers.",
                    known_signal_ids=("routing-reversal-signal",),
                    affected_entity_ids=("response_delay", "service_access"),
                    counterfactual_hypothesis="Earlier routing audits could have reduced delay.",
                ),
            ),
            bisociations=(
                Bisociation(
                    id="routing-to-deskilling",
                    title="Automated routing may reduce case workers' diagnostic competence",
                    domain_a="AI-assisted triage",
                    concept_a="automated department classification",
                    domain_b="sociology of work",
                    concept_b="professional deskilling",
                    mechanism="Reduced repeated classification practice may weaken later detection of model errors.",
                    novelty=0.7,
                    mechanism_plausibility=0.8,
                    evidence_support=0.5,
                    potential_impact=0.8,
                    distance_without_bridge=0.6,
                    related_entity_ids=("human_escalation", "review_capacity"),
                ),
            ),
        )

        brief = build_decision_brief(
            project,
            "language_coverage",
            historical_scores={
                "synthetic-routing-retrospective": {
                    "context_similarity": 0.8,
                    "mechanism_similarity": 0.9,
                    "organisational_similarity": 0.7,
                    "technological_similarity": 0.6,
                    "documented_difference": 0.4,
                }
            },
        )

        self.assertTrue(brief.ranked_paths)
        self.assertEqual(
            [item.priority_index for item in brief.prioritized_scenarios],
            sorted(
                (item.priority_index for item in brief.prioritized_scenarios),
                reverse=True,
            ),
        )
        self.assertTrue(
            all(item.action_coverage for item in brief.prioritized_scenarios)
        )
        self.assertTrue(brief.historical_assessments[0].transferable)
        self.assertTrue(brief.bisociation_assessments[0].ready_for_review)
        self.assertGreater(brief.evidence_assessments[-1].strength, 0)

        report = render_decision_report(project, brief)
        self.assertIn("Impact map", report)
        self.assertIn("IF", report)
        self.assertIn("WHEN", report)
        self.assertIn("Way forward", report)
        self.assertIn("Historical perspective", report)
        self.assertIn("Bisociation candidates", report)

    def test_transparent_scores_reject_unfounded_precision(self) -> None:
        project = ProjectModelState(
            project_id="score-test",
            state_id="score-test-v1",
            version=1,
            assumptions=(Assumption("assumption", "A relevant assumption."),),
            variables=(),
            dependencies=(),
            evidence_sources=(
                EvidenceSource(
                    id="support",
                    title="Support",
                    source_reference="https://example.org/support",
                    kind=EvidenceKind.EMPIRICAL_STUDY,
                    summary="Supports the assumption.",
                    published_at=datetime(2026, 1, 1, tzinfo=UTC),
                    retrieved_at=datetime(2026, 1, 2, tzinfo=UTC),
                    supports_entity_ids=("assumption",),
                    relevance=0.8,
                    reliability=0.8,
                    methodological_quality=0.8,
                ),
                EvidenceSource(
                    id="contradiction",
                    title="Contradiction",
                    source_reference="https://example.org/contradiction",
                    kind=EvidenceKind.SYSTEMATIC_REVIEW,
                    summary="Contradicts the assumption.",
                    published_at=datetime(2026, 1, 3, tzinfo=UTC),
                    retrieved_at=datetime(2026, 1, 4, tzinfo=UTC),
                    contradicts_entity_ids=("assumption",),
                    conflicts_with_source_ids=("support",),
                    relevance=0.6,
                    reliability=0.9,
                    methodological_quality=0.9,
                ),
            ),
        )

        evidence = assess_evidence(project, "assumption")

        self.assertGreater(evidence.balance, -1)
        self.assertLess(evidence.balance, 1)
        self.assertEqual(evidence.conflicting_source_count, 1)
        self.assertEqual(
            len(evidence.supporting_source_ids)
            + len(evidence.contradicting_source_ids),
            2,
        )

    def test_unconnected_retro_and_bisociation_models_are_not_approved(self) -> None:
        event = HistoricalEvent(
            id="different-case",
            title="Different historical case",
            occurred_at=datetime(2020, 1, 1, tzinfo=UTC),
            fact_summary="A documented event with a different mechanism.",
            source_references=("https://example.org/event",),
            mechanism="A distinct organisational mechanism.",
        )
        transfer = assess_historical_transfer(
            event,
            context_similarity=0.2,
            mechanism_similarity=0.1,
            organisational_similarity=0.3,
            technological_similarity=0.2,
            documented_difference=0.9,
        )
        candidate = Bisociation(
            id="unsupported-link",
            title="Unsupported creative link",
            domain_a="A",
            concept_a="X",
            domain_b="B",
            concept_b="Y",
            mechanism="A speculative connection without a verified bridge.",
            novelty=0.9,
            mechanism_plausibility=0.2,
            evidence_support=0.1,
            potential_impact=0.8,
            distance_without_bridge=0.9,
        )

        self.assertFalse(transfer.transferable)
        self.assertFalse(assess_bisociation(candidate).ready_for_review)

        rejected = Bisociation(
            id="rejected-link",
            title="Rejected but numerically promising link",
            domain_a="A",
            concept_a="X",
            domain_b="B",
            concept_b="Y",
            mechanism="A reviewed and rejected mechanism.",
            novelty=0.9,
            mechanism_plausibility=0.9,
            evidence_support=0.9,
            potential_impact=0.9,
            distance_without_bridge=0.1,
            approval_status=ApprovalStatus.REJECTED,
        )

        self.assertFalse(assess_bisociation(rejected).ready_for_review)

    def test_advanced_scenarios_require_response_paths(self) -> None:
        project = ProjectModelState(
            project_id="actions",
            state_id="actions-v1",
            version=1,
            assumptions=(Assumption("a", "An assumption."),),
            variables=(),
            dependencies=(),
            future_scenarios=(
                FutureScenario(
                    id="unsupported-scenario",
                    title="The assumption fails",
                    kind=ScenarioKind.IF,
                    premise="The assumption no longer holds.",
                    expected_effect="A consequence becomes material.",
                    horizon=TimeHorizon.IMMEDIATE,
                    related_entity_ids=("a",),
                ),
            ),
        )

        prioritized = prioritize_future_scenarios(project)

        self.assertFalse(prioritized[0].action_coverage)


if __name__ == "__main__":
    unittest.main()
