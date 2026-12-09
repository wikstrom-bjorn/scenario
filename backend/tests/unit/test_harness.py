import json
import unittest
from unittest.mock import patch

from scenario_core import (
    Assumption,
    MockProvider,
    ModelProposal,
    ModelRequest,
    ModelRouter,
    ProjectModelState,
    ScenarioHarness,
    TaskRoute,
)
from scenario_core.harness import REPORT_SYSTEM_PROMPT
from scenario_core.providers import ProviderError


class ScenarioHarnessTest(unittest.TestCase):
    def setUp(self) -> None:
        self.project = ProjectModelState(
            project_id="harness-test",
            state_id="harness-v1",
            version=1,
            assumptions=(Assumption("review", "Human review is meaningful."),),
            variables=(),
            dependencies=(),
        )
        self.brief = ScenarioHarness.brief(self.project, "review")

    def test_report_chat_uses_versioned_brief_context(self) -> None:
        provider = MockProvider(
            {
                "report_chat": {
                    "summary": "Human review remains an explicit assumption.",
                    "citations": ["review"],
                    "uncertainty": "No external evidence is attached.",
                    "proposed_operations": [],
                }
            }
        )

        proposal = ScenarioHarness().ask_report(
            self.project,
            self.brief,
            "What does the report say about review?",
            provider=provider,
        )

        self.assertEqual(proposal.provider, "mock")
        self.assertEqual(provider.requests[0].context["project"]["state_id"], "harness-v1")
        self.assertEqual(provider.requests[0].system_prompt, REPORT_SYSTEM_PROMPT)
        self.assertEqual(proposal.structured["citations"], ["review"])

    def test_report_chat_rejects_incomplete_provider_schema(self) -> None:
        class InvalidProvider:
            name = "invalid"

            def generate(self, request):
                return ModelProposal(
                    provider=self.name,
                    model="invalid",
                    content="{}",
                    structured={},
                    raw_response={},
                )

        with self.assertRaisesRegex(ValueError, "required fields"):
            ScenarioHarness().ask_report(
                self.project,
                self.brief,
                "Explain",
                provider=InvalidProvider(),
            )

    def test_router_rejects_unconfigured_task(self) -> None:
        with self.assertRaisesRegex(KeyError, "No provider route"):
            ModelRouter({}).provider_for("report_chat")

    @patch("scenario_core.providers.urlopen")
    def test_ollama_provider_requires_structured_json(self, urlopen) -> None:
        from scenario_core.providers import OllamaProvider

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return json.dumps(
                    {
                        "choices": [
                            {
                                "message": {
                                    "content": json.dumps(
                                        {
                                            "summary": "Local response",
                                            "citations": [],
                                            "uncertainty": "Low",
                                            "proposed_operations": [],
                                        }
                                    )
                                }
                            }
                        ]
                    }
                ).encode()

        urlopen.return_value = Response()
        provider = OllamaProvider(model="qwen3")
        provider_request = ModelRequest(
            task="report_chat",
            system_prompt="Return JSON.",
            context={"report": "structured"},
            question="What changed?",
        )
        provider.generate(provider_request)

        self.assertEqual(provider_request.task, "report_chat")
        self.assertEqual(urlopen.call_count, 1)

    @patch.dict("os.environ", {}, clear=True)
    def test_api_provider_requires_key(self) -> None:
        with self.assertRaises(ProviderError):
            ModelRouter(
                {
                    "report_chat": TaskRoute(
                        provider="openai-compatible",
                        model="example",
                        base_url="https://example.invalid/v1",
                    )
                }
            ).provider_for("report_chat")


if __name__ == "__main__":
    unittest.main()
