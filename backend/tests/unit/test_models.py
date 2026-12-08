import unittest

from scenario_core import Dependency, ProjectModelState, Variable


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


if __name__ == "__main__":
    unittest.main()
