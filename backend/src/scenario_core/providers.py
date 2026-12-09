from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ProviderError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class ModelRequest:
    task: str
    system_prompt: str
    context: dict
    question: str | None = None


@dataclass(frozen=True, slots=True)
class ModelProposal:
    provider: str
    model: str
    content: str
    structured: dict
    raw_response: dict


class ModelProvider(Protocol):
    name: str

    def generate(self, request: ModelRequest) -> ModelProposal: ...


class JsonHttpProvider:
    name = "openai-compatible"

    def __init__(
        self,
        *,
        model: str,
        base_url: str,
        api_key: str | None = None,
        timeout: float = 120,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def generate(self, request: ModelRequest) -> ModelProposal:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "task": request.task,
                            "question": request.question,
                            "context": request.context,
                        }
                    ),
                },
            ],
            "response_format": {"type": "json_object"},
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            http_request = Request(
                f"{self.base_url}/chat/completions",
                data=json.dumps(payload).encode(),
                headers=headers,
                method="POST",
            )
            with urlopen(http_request, timeout=self.timeout) as response:
                raw = json.loads(response.read().decode())
        except (HTTPError, URLError, TimeoutError) as error:
            raise ProviderError(
                f"{self.name} request failed: {error}"
            ) from error
        return self._proposal(raw)

    def _proposal(self, raw: dict) -> ModelProposal:
        try:
            content = raw["choices"][0]["message"]["content"]
            structured = json.loads(content)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
            raise ProviderError(
                f"{self.name} did not return valid structured JSON."
            ) from error
        if not isinstance(structured, dict):
            raise ProviderError(f"{self.name} response must be a JSON object.")
        return ModelProposal(
            provider=self.name,
            model=self.model,
            content=content,
            structured=structured,
            raw_response=raw,
        )


class OllamaProvider(JsonHttpProvider):
    name = "ollama"

    def __init__(
        self,
        *,
        model: str,
        base_url: str = "http://127.0.0.1:11434/v1",
        timeout: float = 120,
    ) -> None:
        super().__init__(model=model, base_url=base_url, timeout=timeout)


class OpenAICompatibleProvider(JsonHttpProvider):
    name = "openai-compatible"

    def __init__(
        self,
        *,
        model: str,
        base_url: str,
        api_key_env: str = "SCENARIO_API_KEY",
        timeout: float = 120,
    ) -> None:
        api_key = os.environ.get(api_key_env)
        if not api_key:
            raise ProviderError(f"Missing API key environment variable {api_key_env}.")
        super().__init__(
            model=model,
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
        )


class MockProvider:
    name = "mock"

    def __init__(self, responses: dict[str, dict] | None = None) -> None:
        self.responses = responses or {}
        self.requests: list[ModelRequest] = []

    def generate(self, request: ModelRequest) -> ModelProposal:
        self.requests.append(request)
        structured = self.responses.get(
            request.task,
            {
                "summary": "No model-specific response configured.",
                "proposed_operations": [],
                "citations": [],
                "uncertainty": "This is a deterministic mock response.",
            },
        )
        return ModelProposal(
            provider=self.name,
            model="deterministic-mock",
            content=json.dumps(structured),
            structured=structured,
            raw_response={"mock": True},
        )
