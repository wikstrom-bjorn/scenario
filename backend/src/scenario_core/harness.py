from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .models import ProjectModelState
from .operations import DecisionBrief, build_decision_brief
from .providers import (
    ModelProposal,
    ModelProvider,
    ModelRequest,
    OllamaProvider,
    OpenAICompatibleProvider,
)

REPORT_SYSTEM_PROMPT = """You are the Scenario report assistant.
Explain only information present in the supplied structured report and evidence.
Distinguish verified report facts from hypotheses and proposals.
Return one JSON object with:
- summary: concise answer
- citations: list of entity, evidence, or scenario IDs
- uncertainty: explicit limitations
- proposed_operations: list of candidate model operations
Never claim that a proposed operation was applied.
"""


def validate_report_proposal(proposal: ModelProposal) -> ModelProposal:
    required = {"summary", "citations", "uncertainty", "proposed_operations"}
    if not required <= proposal.structured.keys():
        missing = ", ".join(sorted(required - proposal.structured.keys()))
        raise ValueError(f"Provider omitted required fields: {missing}.")
    if not isinstance(proposal.structured["proposed_operations"], list):
        raise TypeError("Provider proposed_operations must be a list.")
    return proposal


@dataclass(frozen=True, slots=True)
class TaskRoute:
    provider: str
    model: str
    base_url: str | None = None
    api_key_env: str = "SCENARIO_API_KEY"


class ModelRouter:
    def __init__(self, routes: Mapping[str, TaskRoute]) -> None:
        self.routes = dict(routes)

    def provider_for(self, task: str) -> ModelProvider:
        try:
            route = self.routes[task]
        except KeyError as error:
            raise KeyError(f"No provider route configured for task {task!r}.") from error
        if route.provider == "ollama":
            return OllamaProvider(
                model=route.model,
                base_url=route.base_url or "http://127.0.0.1:11434/v1",
            )
        if route.provider == "openai-compatible":
            if route.base_url is None:
                raise ValueError("OpenAI-compatible routes require base_url.")
            return OpenAICompatibleProvider(
                model=route.model,
                base_url=route.base_url,
                api_key_env=route.api_key_env,
            )
        raise ValueError(f"Unknown provider {route.provider!r}.")


class ScenarioHarness:
    def __init__(self, router: ModelRouter | None = None) -> None:
        self.router = router

    @staticmethod
    def brief(
        project: ProjectModelState,
        source_id: str,
        *,
        historical_scores: dict[str, dict[str, float]] | None = None,
    ) -> DecisionBrief:
        return build_decision_brief(
            project,
            source_id,
            historical_scores=historical_scores,
        )

    def ask_report(
        self,
        project: ProjectModelState,
        brief: DecisionBrief,
        question: str,
        *,
        provider: ModelProvider | None = None,
    ) -> ModelProposal:
        if provider is None:
            if self.router is None:
                raise ValueError("A provider or model router is required.")
            provider = self.router.provider_for("report_chat")
        request = ModelRequest(
            task="report_chat",
            system_prompt=REPORT_SYSTEM_PROMPT,
            question=question,
            context={
                "project": {
                    "project_id": project.project_id,
                    "state_id": project.state_id,
                    "version": project.version,
                },
                "brief": {
                    "source_id": brief.source_id,
                    "ranked_paths": [
                        {
                            "node_path": item.path.node_path,
                            "explanations": item.path.explanations,
                            "impact_index": item.impact_index,
                            "confidence_index": item.confidence_index,
                            "severity_index": item.severity_index,
                            "basis": item.basis,
                            "uncertainty": item.uncertainty,
                        }
                        for item in brief.ranked_paths
                    ],
                    "evidence": [
                        {
                            "entity_id": item.entity_id,
                            "strength": item.strength,
                            "balance": item.balance,
                            "supporting": item.supporting_source_ids,
                            "contradicting": item.contradicting_source_ids,
                        }
                        for item in brief.evidence_assessments
                    ],
                    "scenarios": [
                        {
                            "id": item.scenario.id,
                            "kind": item.scenario.kind.value,
                            "title": item.scenario.title,
                            "premise": item.scenario.premise,
                            "trigger": item.scenario.trigger,
                            "priority": item.priority_index,
                            "confidence_index": item.confidence_index,
                            "severity_index": item.severity_index,
                            "risks": item.affected_risk_ids,
                            "action_coverage": item.action_coverage,
                        }
                        for item in brief.prioritized_scenarios
                    ],
                },
                "evidence_sources": [
                    {
                        "id": source.id,
                        "title": source.title,
                        "reference": source.source_reference,
                        "kind": source.kind.value,
                        "summary": source.summary,
                    }
                    for source in project.evidence_sources
                ],
            },
        )
        return validate_report_proposal(provider.generate(request))
