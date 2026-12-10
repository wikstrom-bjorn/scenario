import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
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
from scenario_core.harness import (
    REPORT_SYSTEM_PROMPT,
    propose_external_update,
    propose_project_draft,
)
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

    @patch("urllib.request.OpenerDirector.open")
    def test_eu_ai_act_mode_fetches_source_for_report_review(self, urlopen) -> None:
        class Response:
            status = 200
            def __init__(self):
                self.headers = {"Content-Type": "text/html; charset=utf-8"}
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, *_args):
                return b"<html><main><h1>AI Act</h1><p>Risk-based rules for artificial intelligence systems in Europe.</p></main></html>"

        urlopen.return_value = Response()
        provider = MockProvider()
        ScenarioHarness().ask_report(
            self.project, self.brief, "Review this use case", provider=provider,
            eu_ai_act=True,
        )
        request = provider.requests[0]
        self.assertIn("Risk-based rules for artificial intelligence systems in Europe.", request.context["eu_ai_act_source"]["content"])
        self.assertEqual(
            request.context["eu_ai_act_source"]["url"],
            "https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai",
        )
        self.assertIn("EU AI Act", request.system_prompt)
        self.assertIn("retrieved_at", request.context["eu_ai_act_source"])
        urlopen.assert_called_once()

    @patch("scenario_core.harness.load_eu_ai_act_context", return_value={"url": "https://example.test/ai", "content": "Verified source"})
    def test_eu_ai_act_mode_applies_to_project_draft(self, load_source) -> None:
        provider = MockProvider({"project_draft": {
            "summary": "Draft", "assumptions": [], "variables": [],
            "dependencies": [], "consequences": [], "open_questions": [],
        }})
        propose_project_draft("A public service uses AI", provider=provider, eu_ai_act=True)
        request = provider.requests[0]
        self.assertIn("EU AI Act", request.system_prompt)
        self.assertEqual(request.context["eu_ai_act_source"]["content"], "Verified source")
        load_source.assert_called_once()

    @patch("scenario_core.harness.load_eu_ai_act_context", return_value={"url": "https://example.test/ai", "content": "Verified source"})
    def test_eu_ai_act_mode_applies_to_external_update_review(self, load_source) -> None:
        provider = MockProvider({"external_update_proposal": {
            "summary": "Change", "affected_entity_ids": [], "rationale": "No known entities affected",
        }})
        propose_external_update(
            self.project, "New deployment in EU", provider=provider, eu_ai_act=True,
        )
        self.assertIn("EU AI Act", provider.requests[0].system_prompt)
        self.assertEqual(provider.requests[0].context["eu_ai_act_source"]["content"], "Verified source")
        load_source.assert_called_once()

    def test_cli_eu_ai_act_switch_records_fetched_source(self) -> None:
        from scenario_core.cli import main
        with tempfile.TemporaryDirectory() as directory:
            context = Path(directory) / "report.json"
            context.write_text('{"project": "test"}', encoding="utf-8")
            output = io.StringIO()
            source = {"url": "https://example.test/ai", "content": "Source text", "retrieved_at": "2026-01-01", "sha256": "abc"}
            with patch.object(sys, "argv", ["scenario", "ask", str(context), "Review", "--eu-ai-act"]), \
                 patch("scenario_core.cli.load_eu_ai_act_context", return_value=source, create=True) as load, \
                 redirect_stdout(output):
                main()
            response = json.loads(output.getvalue())
            self.assertEqual(response["source_context"]["url"], source["url"])
            self.assertEqual(response["source_context"]["sha256"], "abc")
            load.assert_called_once()

    @patch("urllib.request.OpenerDirector.open")
    def test_source_extraction_stops_at_main_end_after_void_tags(self, urlopen) -> None:
        from scenario_core.eu_ai_act import load_eu_ai_act_context
        class Response:
            status = 200
            def __init__(self):
                self.headers = {"Content-Type": "text/html"}
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, *_args):
                return b"<main><img src='x'><p>Risk-based rules for artificial intelligence systems in Europe.</p></main><footer>UNRELATED FOOTER</footer>"
        urlopen.return_value = Response()
        self.assertNotIn("UNRELATED FOOTER", load_eu_ai_act_context()["content"])

    @patch("urllib.request.OpenerDirector.open", side_effect=OSError("network unavailable"))
    def test_eu_ai_act_mode_fails_closed_when_source_unavailable(self, _urlopen) -> None:
        provider = MockProvider()
        with self.assertRaisesRegex(ValueError, "could not be fetched"):
            ScenarioHarness().ask_report(
                self.project, self.brief, "Review", provider=provider, eu_ai_act=True,
            )
        self.assertEqual(provider.requests, [])

    @patch("urllib.request.OpenerDirector.open")
    def test_eu_ai_act_source_rejects_redirect_to_other_host(self, urlopen) -> None:
        from scenario_core.eu_ai_act import load_eu_ai_act_context
        class Response:
            status = 200
            def __init__(self):
                self.headers = {"Content-Type": "text/html"}
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def geturl(self):
                return "https://example.invalid/replacement"
            def read(self, *_args):
                return b"<main>Unrelated substituted content that should never reach the model.</main>"
        urlopen.return_value = Response()
        with self.assertRaisesRegex(ValueError, "unexpected URL"):
            load_eu_ai_act_context()

    @patch("scenario_core.harness.load_eu_ai_act_context", side_effect=AssertionError("unexpected fetch"))
    def test_eu_ai_act_mode_is_off_by_default(self, load_source) -> None:
        provider = MockProvider()
        ScenarioHarness().ask_report(self.project, self.brief, "Review", provider=provider)
        self.assertNotIn("eu_ai_act_source", provider.requests[0].context)
        self.assertEqual(provider.requests[0].system_prompt, REPORT_SYSTEM_PROMPT)
        load_source.assert_not_called()

    @patch("urllib.request.OpenerDirector.open")
    def test_source_extraction_stops_at_main_end_when_paragraph_unclosed(self, urlopen) -> None:
        from scenario_core.eu_ai_act import load_eu_ai_act_context
        class Response:
            status = 200
            def __init__(self):
                self.headers = {"Content-Type": "text/html"}
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, *_args):
                return b"<main><p>Risk-based rules for artificial intelligence systems in Europe.</main><footer>UNRELATED FOOTER</footer>"
        urlopen.return_value = Response()
        self.assertNotIn("UNRELATED FOOTER", load_eu_ai_act_context()["content"])

    def test_eu_ai_act_source_rejects_redirect_before_following(self) -> None:
        from urllib.request import Request

        from scenario_core.eu_ai_act import _RejectRedirect
        handler = _RejectRedirect()
        original = Request("https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai")
        with self.assertRaisesRegex(ValueError, "redirect"):
            handler.redirect_request(
                original, None, 302, "Found", {}, "http://127.0.0.1/private",
            )

    @patch("urllib.request.build_opener")
    def test_eu_ai_act_loader_installs_no_redirect_handler(self, build_opener) -> None:
        from scenario_core.eu_ai_act import _RejectRedirect, load_eu_ai_act_context
        class Response:
            status = 200
            def __init__(self):
                self.headers = {"Content-Type": "text/html"}
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, *_args):
                return b"<main>Risk-based rules for artificial intelligence systems in Europe.</main>"
        build_opener.return_value.open.return_value = Response()
        with patch("urllib.request.urlopen", side_effect=AssertionError("unsafe urlopen")):
            load_eu_ai_act_context()
        self.assertIsInstance(build_opener.call_args.args[0], _RejectRedirect)

    @patch("urllib.request.OpenerDirector.open")
    def test_eu_ai_act_source_rejects_different_page_on_same_host(self, opener_open) -> None:
        from scenario_core.eu_ai_act import load_eu_ai_act_context
        class Response:
            status = 200
            def __init__(self):
                self.headers = {"Content-Type": "text/html"}
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def geturl(self):
                return "https://digital-strategy.ec.europa.eu/en/policies/unrelated"
            def read(self, *_args):
                return b"<main>Unrelated substituted content that should never reach the model.</main>"
        opener_open.return_value = Response()
        with self.assertRaisesRegex(ValueError, "unexpected URL"):
            load_eu_ai_act_context()

    @patch("urllib.request.OpenerDirector.open")
    def test_eu_ai_act_source_rejects_unknown_encoding(self, opener_open) -> None:
        from email.message import Message

        from scenario_core.eu_ai_act import load_eu_ai_act_context
        class Response:
            status = 200
            def __init__(self):
                self.headers = Message()
                self.headers["Content-Type"] = "text/html; charset=not-a-real-charset"
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, *_args):
                return b"<main>Risk-based rules for artificial intelligence systems in Europe.</main>"
        opener_open.return_value = Response()
        with self.assertRaisesRegex(ValueError, "encoding"):
            load_eu_ai_act_context()

    def test_cli_reports_provider_failure_without_traceback(self) -> None:
        from scenario_core.cli import main
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "context.json"
            path.write_text("{}", encoding="utf-8")
            with patch.object(sys, "argv", ["scenario", "ask", str(path), "Review"]), \
                 patch("scenario_core.cli.MockProvider") as provider, \
                 self.assertRaises(SystemExit) as exit_info:
                provider.return_value.generate.side_effect = ProviderError("No valid structured response")
                main()
            self.assertEqual(exit_info.exception.code, 2)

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
