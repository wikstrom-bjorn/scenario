import unittest
from datetime import UTC, datetime

from scenario_core import (
    Assumption,
    Dependency,
    EvidenceKind,
    EvidenceSource,
    ProjectModelState,
    Variable,
)


class ProjectModelStateTest(unittest.TestCase):
    def test_requires_immutable_model_collections(self) -> None:
        with self.assertRaisesRegex(TypeError, "immutable tuples"):
            ProjectModelState(
                project_id="project",
                state_id="state-v1",
                version=1,
                assumptions=[],
                variables=(),
                dependencies=(),
            )

    def test_rejects_dependencies_with_unknown_endpoints(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown source"):
            ProjectModelState(
                project_id="project",
                state_id="state-v1",
                version=1,
                assumptions=(),
                variables=(Variable("known", "Known", True),),
                dependencies=(
                    Dependency(
                        id="invalid-edge",
                        source_id="missing",
                        target_id="known",
                        rationale="This edge is invalid.",
                    ),
                ),
            )

    def test_rejects_unknown_evidence_conflict_references(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown conflicts"):
            ProjectModelState(
                project_id="project",
                state_id="state-v1",
                version=1,
                assumptions=(Assumption("assumption", "An assumption."),),
                variables=(),
                dependencies=(),
                evidence_sources=(
                    EvidenceSource(
                        id="known",
                        title="Known source",
                        source_reference="https://example.org/known",
                        kind=EvidenceKind.EMPIRICAL_STUDY,
                        summary="Supports the assumption.",
                        published_at=datetime(2026, 1, 1, tzinfo=UTC),
                        retrieved_at=datetime(2026, 1, 2, tzinfo=UTC),
                        supports_entity_ids=("assumption",),
                        conflicts_with_source_ids=("missing",),
                    ),
                ),
            )


if __name__ == "__main__":
    unittest.main()
