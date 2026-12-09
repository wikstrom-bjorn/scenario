from datetime import UTC, datetime
from pathlib import Path

from scenario_core import (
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
    assess_scenario_priority_sensitivity,
    build_decision_brief,
    write_decision_report,
)


def build_project() -> ProjectModelState:
    source_url = (
        "https://github.com/jchauhan009/Government-Public-Sector---"
        "AI-Driven-Citizen-Grievance-Sentiment-Analysis-System"
    )
    now = datetime(2026, 12, 9, 9, 0, tzinfo=UTC)
    return ProjectModelState(
        project_id="citizen-grievance-triage",
        state_id="demo-v1",
        version=1,
        assumptions=(
            Assumption(
                "language_coverage",
                "The model represents the language patterns used by citizens.",
            ),
            Assumption(
                "meaningful_review",
                "Uncertain and sensitive cases receive meaningful human review.",
            ),
        ),
        variables=(
            Variable("routing_accuracy", "Correct department routing", "high"),
            Variable("review_capacity", "Human review capacity", "limited"),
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
                "language-to-routing",
                "language_coverage",
                "routing_accuracy",
                "Represented language patterns support correct routing.",
                claim_basis=ClaimBasis.EVIDENCE_SUPPORTED,
                evidence_references=(source_url,),
                severity=0.4,
            ),
            Dependency(
                "routing-to-delay",
                "routing_accuracy",
                "response_delay",
                "Correct initial routing reduces repeated transfers and delay.",
                claim_basis=ClaimBasis.EXPERT_ASSESSED,
                severity=0.5,
            ),
            Dependency(
                "delay-to-access",
                "response_delay",
                "service_access",
                "Long delays can obstruct timely access to the intended service.",
                claim_basis=ClaimBasis.HYPOTHETICAL,
                severity=0.75,
            ),
            Dependency(
                "review-to-capacity",
                "meaningful_review",
                "review_capacity",
                "Meaningful escalation depends on available review capacity.",
                claim_basis=ClaimBasis.MODEL_DERIVED,
                severity=0.5,
            ),
            Dependency(
                "capacity-to-trust",
                "review_capacity",
                "institutional_trust",
                "Visible and meaningful review can support trust in the process.",
                claim_basis=ClaimBasis.EXPERT_ASSESSED,
                severity=0.65,
            ),
            Dependency(
                "access-to-trust",
                "service_access",
                "institutional_trust",
                "Accessible complaint handling can support institutional trust.",
                claim_basis=ClaimBasis.EXPERT_ASSESSED,
                severity=0.6,
            ),
        ),
        risk_assessments=(
            RiskAssessment(
                id="unequal-access",
                description="Language groups may receive slower or incorrect routing.",
                related_entity_ids=("routing_accuracy", "service_access"),
                affected_groups=("citizens with minority languages",),
            ),
            RiskAssessment(
                id="nominal-review",
                description="Reviewers may accept model output without independent examination.",
                related_entity_ids=("review_capacity", "institutional_trust"),
                affected_groups=("complainants", "case workers"),
            ),
        ),
        evidence_sources=(
            EvidenceSource(
                id="open-triage-implementation",
                title="Open citizen-grievance triage implementation",
                source_reference=source_url,
                kind=EvidenceKind.OFFICIAL_REPORT,
                summary=(
                    "The open implementation proposes automated classification, "
                    "routing and sentiment analysis."
                ),
                published_at=now,
                retrieved_at=now,
                supports_entity_ids=("language_coverage",),
                relevance=0.7,
                reliability=0.6,
                methodological_quality=0.4,
            ),
            EvidenceSource(
                id="review-expert-assessment",
                title="Scenario research assessment",
                source_reference="internal://scenario-demo/expert-assessment",
                kind=EvidenceKind.EXPERT_ASSESSMENT,
                summary="Uncertain cases require a bounded and meaningful escalation path.",
                published_at=now,
                retrieved_at=now,
                supports_entity_ids=("meaningful_review",),
                relevance=0.9,
                reliability=0.7,
                methodological_quality=0.5,
            ),
        ),
        change_signals=(
            ChangeSignal(
                id="correction-rate",
                description="Manual routing corrections exceed the agreed threshold.",
                related_entity_ids=("routing_accuracy",),
                source_evidence_ids=("open-triage-implementation",),
                observed_at=now,
            ),
        ),
        response_actions=(
            ResponseAction(
                id="language-routing-audit",
                description="Audit routing outcomes by language group and complaint type.",
                responsible_role="Service owner",
                trigger="Manual routing corrections exceed 5 percent.",
                related_entity_ids=("routing_accuracy", "service_access"),
                indicator="Correction rate by language group",
                horizon=TimeHorizon.SIX_MONTHS,
            ),
        ),
        future_scenarios=(
            FutureScenario(
                id="language-pattern-shift",
                title="Citizen language differs from evaluation data",
                kind=ScenarioKind.IF,
                premise="A material citizen group uses patterns absent from evaluation.",
                expected_effect="Misrouting and delay increase for that group.",
                horizon=TimeHorizon.SIX_MONTHS,
                related_entity_ids=("language_coverage",),
                action_ids=("language-routing-audit",),
            ),
            FutureScenario(
                id="correction-threshold-crossed",
                title="Routing correction threshold is crossed",
                kind=ScenarioKind.WHEN,
                premise="Measured routing corrections exceed the operational threshold.",
                expected_effect="Language coverage and human review require reassessment.",
                horizon=TimeHorizon.IMMEDIATE,
                related_entity_ids=("routing_accuracy",),
                trigger="Correction rate exceeds 5 percent.",
                action_ids=("language-routing-audit",),
            ),
        ),
        historical_events=(
            HistoricalEvent(
                id="transfer-delay-retrospective",
                title="Synthetic retrospective: delayed referral",
                occurred_at=datetime(2025, 6, 1, 12, 0, tzinfo=UTC),
                fact_summary=(
                    "A simulated prior exercise found that repeated transfers delayed "
                    "resolution."
                ),
                source_references=("internal://scenario-demo/synthetic-event",),
                mechanism="Incorrect initial routing creates repeated transfers.",
                known_signal_ids=("correction-rate",),
                affected_entity_ids=("response_delay", "service_access"),
                counterfactual_hypothesis=(
                    "Earlier disaggregated routing checks could have reduced delay."
                ),
            ),
        ),
        bisociations=(
            Bisociation(
                id="routing-to-deskilling",
                title="Automated routing may reduce diagnostic competence",
                domain_a="AI-assisted triage",
                concept_a="automated classification",
                domain_b="sociology of work",
                concept_b="professional deskilling",
                mechanism=(
                    "Reduced repeated practice may weaken later detection of model errors."
                ),
                novelty=0.7,
                mechanism_plausibility=0.8,
                evidence_support=0.5,
                potential_impact=0.8,
                distance_without_bridge=0.6,
                related_entity_ids=("meaningful_review", "review_capacity"),
            ),
        ),
    )


def main() -> None:
    project = build_project()
    brief = build_decision_brief(
        project,
        "language_coverage",
        historical_scores={
            "transfer-delay-retrospective": {
                "context_similarity": 0.8,
                "mechanism_similarity": 0.9,
                "organisational_similarity": 0.7,
                "technological_similarity": 0.6,
                "documented_difference": 0.4,
            }
        },
    )
    output = Path(__file__).with_name("citizen-triage-report.html")
    sensitivity = assess_scenario_priority_sensitivity(project)
    write_decision_report(
        output,
        project,
        brief,
        title="Scenario example: AI-assisted citizen grievance triage",
        sensitivity=sensitivity,
    )
    print(output)


if __name__ == "__main__":
    main()
