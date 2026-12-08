import unittest
from datetime import datetime, timezone

from scenario_core import (
    Assumption,
    Consequence,
    Dependency,
    ExternalUpdate,
    ProjectModelState,
    RiskAssessment,
    RiskStatus,
    Variable,
    record_external_update,
    review_risk_assessment,
)


class ReassessmentTest(unittest.TestCase):
    def setUp(self) -> None:
        self.project_state = ProjectModelState(
            project_id="public-service-ai",
            state_id="project-state-v1",
            version=1,
            assumptions=(
                Assumption("human_oversight", "Human oversight remains active."),
            ),
            variables=(
                Variable("competence", "Organisational competence", "high"),
                Variable("unrelated", "Unrelated condition", "stable"),
            ),
            dependencies=(
                Dependency(
                    "oversight_to_competence",
                    "human_oversight",
                    "competence",
                    "Oversight gives staff regular practice evaluating system output.",
                ),
                Dependency(
                    "competence_to_trust",
                    "competence",
                    "institutional_trust",
                    "Staff competence supports reliable public services.",
                ),
            ),
            consequences=(
                Consequence("institutional_trust", "Institutional trust may change."),
            ),
            risk_assessments=(
                RiskAssessment(
                    id="trust-risk",
                    description="Service users may lose trust in the institution.",
                    related_entity_ids=("institutional_trust",),
                    affected_groups=("service users",),
                    status=RiskStatus.MITIGATED,
                    mitigation="Maintain human review of consequential decisions.",
                ),
                RiskAssessment(
                    id="unrelated-risk",
                    description="An unrelated condition may create operational delay.",
                    related_entity_ids=("unrelated",),
                ),
            ),
        )
        self.update = ExternalUpdate(
            id="new-oversight-guidance",
            summary="New guidance changes the oversight requirements.",
            source_reference="https://example.org/oversight-guidance",
            affected_entity_ids=("human_oversight",),
            recorded_at=datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc),
        )

    def test_external_update_reopens_only_connected_risks_in_new_state(self) -> None:
        result = record_external_update(
            self.project_state,
            self.update,
            new_state_id="project-state-v2",
        )

        self.assertEqual(result.state.version, 2)
        self.assertEqual(result.state.parent_state_id, "project-state-v1")
        self.assertEqual(
            result.impact.affected_entity_ids,
            ("human_oversight", "competence", "institutional_trust"),
        )
        self.assertEqual(result.impact.affected_risk_ids, ("trust-risk",))
        self.assertEqual(
            result.state.risk_assessments[0].status,
            RiskStatus.NEEDS_REVIEW,
        )
        self.assertEqual(
            result.state.risk_assessments[0].mitigation,
            "Maintain human review of consequential decisions.",
        )
        self.assertEqual(
            result.state.risk_assessments[1].status,
            RiskStatus.UNASSESSED,
        )
        self.assertEqual(
            self.project_state.risk_assessments[0].status,
            RiskStatus.MITIGATED,
        )

    def test_review_closes_reassessment_without_overwriting_previous_state(self) -> None:
        update_result = record_external_update(
            self.project_state,
            self.update,
            new_state_id="project-state-v2",
        )

        reviewed_state = review_risk_assessment(
            update_result.state,
            risk_id="trust-risk",
            status=RiskStatus.MITIGATED,
            review_note="The existing control remains effective after review.",
            mitigation="Retain human review and audit sampled decisions quarterly.",
            new_state_id="project-state-v3",
        )

        self.assertEqual(reviewed_state.version, 3)
        self.assertEqual(reviewed_state.parent_state_id, "project-state-v2")
        self.assertEqual(
            reviewed_state.risk_assessments[0].status,
            RiskStatus.MITIGATED,
        )
        self.assertEqual(
            update_result.state.risk_assessments[0].status,
            RiskStatus.NEEDS_REVIEW,
        )

    def test_mitigated_risk_requires_a_recorded_mitigation(self) -> None:
        with self.assertRaisesRegex(ValueError, "must record the mitigation"):
            review_risk_assessment(
                self.project_state,
                risk_id="trust-risk",
                status=RiskStatus.MITIGATED,
                review_note="Reviewed.",
                new_state_id="project-state-v2",
            )

    def test_external_update_rejects_unknown_entities(self) -> None:
        invalid_update = ExternalUpdate(
            id="unknown-entity-update",
            summary="An update references a model entity that does not exist.",
            source_reference="https://example.org/update",
            affected_entity_ids=("missing",),
            recorded_at=datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc),
        )

        with self.assertRaisesRegex(ValueError, "unknown entities"):
            record_external_update(
                self.project_state,
                invalid_update,
                new_state_id="project-state-v2",
            )


if __name__ == "__main__":
    unittest.main()
