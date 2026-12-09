from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .eu_ai_act import EU_AI_ACT_PROMPT, load_eu_ai_act_context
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


DRAFT_SYSTEM_PROMPT = """You help bootstrap a Scenario project model from unstructured
source material (a README, project description, or repository summary).

Propose a DRAFT only. Every item you propose is a hypothesis for a human to review,
correct, or reject before it is treated as a real project model — never present it as
already verified.

Return one JSON object with:
- summary: one paragraph describing what the project appears to do
- assumptions: list of {id, statement} - things the project seems to assume are true
- variables: list of {id, name, value} - things that can change and matter
- dependencies: list of {id, source_id, target_id, rationale} - source_id and
  target_id must each reference an id you proposed in assumptions or variables above,
  never an id you did not also propose
- consequences: list of {id, description} - plausible downstream effects
- open_questions: list of strings - things you could not infer from the source
  material and a human must supply

Keep ids short, lowercase, and underscore_separated. Do not invent specific
statistics, named incidents, or named organizations that are not present in the
supplied source material.
"""


def validate_draft_proposal(proposal: ModelProposal) -> ModelProposal:
    required = {
        "summary",
        "assumptions",
        "variables",
        "dependencies",
        "consequences",
        "open_questions",
    }
    missing = required - proposal.structured.keys()
    if missing:
        raise ValueError(
            f"Draft proposal omitted required fields: {', '.join(sorted(missing))}."
        )
    list_fields = (
        "assumptions",
        "variables",
        "dependencies",
        "consequences",
        "open_questions",
    )
    for field_name in list_fields:
        if not isinstance(proposal.structured[field_name], list):
            raise TypeError(f"Draft proposal {field_name!r} must be a list.")
    for field_name, required_fields in {
        "assumptions": ("id", "statement"),
        "variables": ("id", "name", "value"),
        "consequences": ("id", "description"),
        "dependencies": ("id", "source_id", "target_id", "rationale"),
    }.items():
        for item in proposal.structured[field_name]:
            if not isinstance(item, dict) or any(key not in item for key in required_fields):
                raise ValueError(f"Draft {field_name} item lacks required fields.")
    known_ids = {
        item["id"]
        for field_name in ("assumptions", "variables")
        for item in proposal.structured[field_name]
        if isinstance(item, dict) and "id" in item
    }
    for dependency in proposal.structured["dependencies"]:
        if not isinstance(dependency, dict):
            raise TypeError("Each proposed dependency must be an object.")
        for endpoint in ("source_id", "target_id"):
            if dependency.get(endpoint) not in known_ids:
                raise ValueError(
                    f"Draft dependency {dependency.get('id', '<no id>')!r} "
                    f"references {endpoint} {dependency.get(endpoint)!r}, which the "
                    "draft did not also propose as an assumption or variable — a "
                    "draft must be internally self-consistent before a human reviews "
                    "it, or review becomes unreliable."
                )
    return proposal


def propose_project_draft(
    source_text: str, *, provider: ModelProvider, eu_ai_act: bool = False,
) -> ModelProposal:
    """Asks a provider to propose a first-draft project model from unstructured
    text (a README, repo summary, idea document, ...). The result is never
    applied automatically — it is meant to be reviewed, corrected and saved as
    a TOML project definition by a human (see `loader.write_project_template`
    for the format) before `build_decision_brief` ever sees it.
    """
    request = ModelRequest(
        task="project_draft",
        system_prompt=DRAFT_SYSTEM_PROMPT + (EU_AI_ACT_PROMPT if eu_ai_act else ""),
        question="Propose a draft Scenario project model from the supplied source material.",
        context={
            "source_text": source_text,
            **({"eu_ai_act_source": load_eu_ai_act_context()} if eu_ai_act else {}),
        },
    )
    return validate_draft_proposal(provider.generate(request))


UPDATE_SYSTEM_PROMPT = """You help a user work out which parts of an existing,
already human-reviewed Scenario project model might need re-examining after a
change — for example a code change, a commit range, or a described event.

You are given the IDs of entities that already exist in the project (assumptions,
variables, consequences) and a description of what changed. Propose:
- summary: one or two sentences on what changed
- affected_entity_ids: a list drawn ONLY from the provided known_entity_ids - never
  invent an id that is not in that list
- rationale: one sentence per affected id explaining why you think it is relevant

If you cannot connect the change to any known entity with a defensible reason, return
an empty affected_entity_ids list rather than guessing at one.
"""


def validate_update_proposal(
    proposal: ModelProposal, known_entity_ids: tuple[str, ...]
) -> ModelProposal:
    required = {"summary", "affected_entity_ids", "rationale"}
    missing = required - proposal.structured.keys()
    if missing:
        raise ValueError(
            f"Update proposal omitted required fields: {', '.join(sorted(missing))}."
        )
    affected = proposal.structured["affected_entity_ids"]
    if not isinstance(affected, list):
        raise TypeError("Update proposal affected_entity_ids must be a list.")
    unknown = sorted(set(affected) - set(known_entity_ids))
    if unknown:
        raise ValueError(
            "Update proposal references entity IDs that do not exist in this "
            f"project model: {', '.join(unknown)}. A proposal must only reference "
            "entities that already exist in the reviewed project — an invented ID "
            "must never be silently accepted."
        )
    return proposal


def propose_external_update(
    project: ProjectModelState, change_description: str, *,
    provider: ModelProvider, eu_ai_act: bool = False,
) -> ModelProposal:
    """Asks a provider which already-known entities in `project` are plausibly
    affected by `change_description` (e.g. a git log/diff summary). The caller
    must still have a human confirm `affected_entity_ids` before passing them
    to `operations.record_external_update` — this function only rejects
    proposals that invent IDs outside the project; it does not vouch for
    whether the surviving IDs are actually correct.
    """
    known_entity_ids = tuple(
        node.id
        for node in (
            *project.assumptions,
            *project.variables,
            *project.consequences,
        )
    )
    request = ModelRequest(
        task="external_update_proposal",
        system_prompt=UPDATE_SYSTEM_PROMPT + (EU_AI_ACT_PROMPT if eu_ai_act else ""),
        question="Which known entities are plausibly affected by this change?",
        context={
            "known_entity_ids": known_entity_ids,
            "change_description": change_description,
            **({"eu_ai_act_source": load_eu_ai_act_context()} if eu_ai_act else {}),
        },
    )
    return validate_update_proposal(provider.generate(request), known_entity_ids)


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
        eu_ai_act: bool = False,
    ) -> ModelProposal:
        if provider is None:
            if self.router is None:
                raise ValueError("A provider or model router is required.")
            provider = self.router.provider_for("report_chat")
        request = ModelRequest(
            task="report_chat",
            system_prompt=REPORT_SYSTEM_PROMPT + (EU_AI_ACT_PROMPT if eu_ai_act else ""),
            question=question,
            context={
                **({"eu_ai_act_source": load_eu_ai_act_context()} if eu_ai_act else {}),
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
