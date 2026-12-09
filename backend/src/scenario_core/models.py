from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import TypeAlias

Scalar: TypeAlias = str | int | float | bool | None


class AssumptionStatus(StrEnum):
    ACTIVE = "active"
    CHALLENGED = "challenged"
    INVALIDATED = "invalidated"
    REPLACED = "replaced"


class ClaimBasis(StrEnum):
    EVIDENCE_SUPPORTED = "evidence_supported"
    MODEL_DERIVED = "model_derived"
    EXPERT_ASSESSED = "expert_assessed"
    HYPOTHETICAL = "hypothetical"


class InfluenceDirection(StrEnum):
    INCREASES = "increases"
    DECREASES = "decreases"
    CONDITIONAL = "conditional"
    UNKNOWN = "unknown"


class UncertaintyType(StrEnum):
    EPISTEMIC = "epistemic"
    ALEATORY = "aleatory"
    MODEL = "model"
    SCENARIO = "scenario"


class RiskStatus(StrEnum):
    UNASSESSED = "unassessed"
    NEEDS_REVIEW = "needs_review"
    MITIGATED = "mitigated"
    ACCEPTED = "accepted"
    UNRESOLVED = "unresolved"


class EvidenceKind(StrEnum):
    PRIMARY_LAW = "primary_law"
    SYSTEMATIC_REVIEW = "systematic_review"
    EMPIRICAL_STUDY = "empirical_study"
    OFFICIAL_REPORT = "official_report"
    STANDARD = "standard"
    INCIDENT_REPORT = "incident_report"
    EXPERT_ASSESSMENT = "expert_assessment"
    NEWS_SIGNAL = "news_signal"


class TimeHorizon(StrEnum):
    IMMEDIATE = "immediate"
    SIX_MONTHS = "six_months"
    ONE_YEAR = "one_year"
    THREE_YEARS = "three_years"
    TEN_YEARS = "ten_years"


class ScenarioKind(StrEnum):
    BASELINE = "baseline"
    IF = "if"
    WHEN = "when"
    COMBINATION = "combination"


class ApprovalStatus(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"


def _validate_unit_interval(name: str, value: float) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise TypeError(f"{name} must be numeric.")
    if not 0 <= value <= 1:
        raise ValueError(f"{name} must be between 0 and 1.")


@dataclass(frozen=True, slots=True)
class Assumption:
    id: str
    statement: str
    status: AssumptionStatus = AssumptionStatus.ACTIVE


@dataclass(frozen=True, slots=True)
class Variable:
    id: str
    name: str
    value: Scalar


@dataclass(frozen=True, slots=True)
class Consequence:
    id: str
    description: str
    uncertainty: UncertaintyType = UncertaintyType.MODEL


@dataclass(frozen=True, slots=True)
class EvidenceSource:
    id: str
    title: str
    source_reference: str
    kind: EvidenceKind
    summary: str
    published_at: datetime
    retrieved_at: datetime
    supports_entity_ids: tuple[str, ...] = ()
    contradicts_entity_ids: tuple[str, ...] = ()
    relevance: float = 1.0
    reliability: float = 1.0
    methodological_quality: float = 1.0
    conflicts_with_source_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (
            not self.id
            or not self.title.strip()
            or not self.source_reference.strip()
            or not self.summary.strip()
        ):
            raise ValueError("Evidence sources require an ID, title, source and summary.")
        for field_name in ("supports_entity_ids", "contradicts_entity_ids"):
            value = getattr(self, field_name)
            if not isinstance(value, tuple):
                raise TypeError(f"Evidence {field_name} must be an immutable tuple.")
            if len(value) != len(set(value)):
                raise ValueError(f"Evidence {field_name} must be unique.")
        if not isinstance(self.conflicts_with_source_ids, tuple):
            raise TypeError("Evidence conflicts must be an immutable tuple.")
        if len(self.conflicts_with_source_ids) != len(
            set(self.conflicts_with_source_ids)
        ):
            raise ValueError("Evidence conflict IDs must be unique.")
        if not self.supports_entity_ids and not self.contradicts_entity_ids:
            raise ValueError("Evidence must support or contradict at least one entity.")
        for name, value in (
            ("Evidence relevance", self.relevance),
            ("Evidence reliability", self.reliability),
            ("Evidence methodological quality", self.methodological_quality),
        ):
            _validate_unit_interval(name, value)
        for name, value in (
            ("Evidence publication date", self.published_at),
            ("Evidence retrieval date", self.retrieved_at),
        ):
            if not isinstance(value, datetime):
                raise TypeError(f"{name} must be a datetime.")
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must include a timezone.")


@dataclass(frozen=True, slots=True)
class ChangeSignal:
    id: str
    description: str
    related_entity_ids: tuple[str, ...]
    source_evidence_ids: tuple[str, ...]
    observed_at: datetime

    def __post_init__(self) -> None:
        if not self.id or not self.description.strip():
            raise ValueError("Change signals require an ID and description.")
        if not isinstance(self.related_entity_ids, tuple) or not self.related_entity_ids:
            raise TypeError("Change signals require immutable related entity IDs.")
        if not isinstance(self.source_evidence_ids, tuple):
            raise TypeError("Change-signal evidence IDs must be immutable.")
        if self.observed_at.tzinfo is None or self.observed_at.utcoffset() is None:
            raise ValueError("Change-signal dates must include a timezone.")


@dataclass(frozen=True, slots=True)
class ResponseAction:
    id: str
    description: str
    responsible_role: str
    trigger: str
    related_entity_ids: tuple[str, ...]
    indicator: str
    horizon: TimeHorizon

    def __post_init__(self) -> None:
        required = (
            self.id,
            self.description,
            self.responsible_role,
            self.trigger,
            self.indicator,
        )
        if any(not value.strip() for value in required):
            raise ValueError("Response actions require complete action fields.")
        if not isinstance(self.related_entity_ids, tuple):
            raise TypeError("Response-action entity IDs must be immutable.")


@dataclass(frozen=True, slots=True)
class FutureScenario:
    id: str
    title: str
    kind: ScenarioKind
    premise: str
    expected_effect: str
    horizon: TimeHorizon
    related_entity_ids: tuple[str, ...]
    trigger: str | None = None
    action_ids: tuple[str, ...] = ()
    uncertainty: UncertaintyType = UncertaintyType.SCENARIO

    def __post_init__(self) -> None:
        if not self.id or not self.title.strip() or not self.premise.strip():
            raise ValueError("Future scenarios require an ID, title and premise.")
        if not self.expected_effect.strip():
            raise ValueError("Future scenarios require an expected effect.")
        if self.kind is ScenarioKind.WHEN and not (self.trigger and self.trigger.strip()):
            raise ValueError("When scenarios require an observable trigger.")
        if not isinstance(self.related_entity_ids, tuple):
            raise TypeError("Future-scenario entity IDs must be immutable.")
        if not isinstance(self.action_ids, tuple):
            raise TypeError("Future-scenario action IDs must be immutable.")


@dataclass(frozen=True, slots=True)
class HistoricalEvent:
    id: str
    title: str
    occurred_at: datetime
    fact_summary: str
    source_references: tuple[str, ...]
    mechanism: str
    known_signal_ids: tuple[str, ...] = ()
    affected_entity_ids: tuple[str, ...] = ()
    counterfactual_hypothesis: str | None = None
    uncertainty: UncertaintyType = UncertaintyType.EPISTEMIC

    def __post_init__(self) -> None:
        required = (self.title, self.fact_summary, self.mechanism)
        if not self.id or any(not value.strip() for value in required):
            raise ValueError("Historical events require complete factual fields.")
        if not isinstance(self.source_references, tuple) or not self.source_references:
            raise TypeError("Historical events require immutable source references.")
        if not isinstance(self.known_signal_ids, tuple):
            raise TypeError("Historical-event signal IDs must be immutable.")
        if not isinstance(self.affected_entity_ids, tuple):
            raise TypeError("Historical-event entity IDs must be immutable.")
        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None:
            raise ValueError("Historical event dates must include a timezone.")


@dataclass(frozen=True, slots=True)
class Bisociation:
    id: str
    title: str
    domain_a: str
    concept_a: str
    domain_b: str
    concept_b: str
    mechanism: str
    novelty: float
    mechanism_plausibility: float
    evidence_support: float
    potential_impact: float
    distance_without_bridge: float
    approval_status: ApprovalStatus = ApprovalStatus.PROPOSED
    related_entity_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        text_fields = (
            self.id,
            self.title,
            self.domain_a,
            self.concept_a,
            self.domain_b,
            self.concept_b,
            self.mechanism,
        )
        if any(not value.strip() for value in text_fields):
            raise ValueError("Bisociations require complete domain and mechanism fields.")
        for name, value in (
            ("Bisociation novelty", self.novelty),
            ("Bisociation plausibility", self.mechanism_plausibility),
            ("Bisociation evidence support", self.evidence_support),
            ("Bisociation impact", self.potential_impact),
            ("Bisociation bridge distance", self.distance_without_bridge),
        ):
            _validate_unit_interval(name, value)
        if not isinstance(self.related_entity_ids, tuple):
            raise TypeError("Bisociation entity IDs must be immutable.")


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    id: str
    description: str
    related_entity_ids: tuple[str, ...]
    affected_groups: tuple[str, ...] = ()
    status: RiskStatus = RiskStatus.UNASSESSED
    mitigation: str | None = None
    residual_risk: str | None = None
    review_note: str | None = None
    evidence_references: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.id or not self.description.strip():
            raise ValueError("Risk assessments require an ID and description.")
        if not isinstance(self.related_entity_ids, tuple) or not self.related_entity_ids:
            raise TypeError("Risk assessments require immutable related entity IDs.")
        if len(self.related_entity_ids) != len(set(self.related_entity_ids)):
            raise ValueError("Risk-assessment entity IDs must be unique.")
        if not isinstance(self.affected_groups, tuple):
            raise TypeError("Affected groups must be immutable tuples.")
        if not isinstance(self.evidence_references, tuple):
            raise TypeError("Evidence references must be immutable tuples.")
        if any(not group.strip() for group in self.affected_groups):
            raise ValueError("Affected groups cannot be empty strings.")
        if self.mitigation is not None and not self.mitigation.strip():
            raise ValueError("Mitigation cannot be an empty string.")
        if self.residual_risk is not None and not self.residual_risk.strip():
            raise ValueError("Residual risk cannot be an empty string.")
        if self.review_note is not None and not self.review_note.strip():
            raise ValueError("Review notes cannot be an empty string.")
        if self.status is RiskStatus.MITIGATED and not self.mitigation:
            raise ValueError("Mitigated risks must record the mitigation.")
        if self.status is RiskStatus.ACCEPTED and not self.residual_risk:
            raise ValueError("Accepted risks must record the residual risk.")


@dataclass(frozen=True, slots=True)
class ExternalUpdate:
    id: str
    summary: str
    source_reference: str
    affected_entity_ids: tuple[str, ...]
    recorded_at: datetime

    def __post_init__(self) -> None:
        if not self.id or not self.summary.strip() or not self.source_reference.strip():
            raise ValueError("External updates require an ID, summary and source.")
        if (
            not isinstance(self.affected_entity_ids, tuple)
            or not self.affected_entity_ids
        ):
            raise TypeError("External updates require immutable affected entity IDs.")
        if len(self.affected_entity_ids) != len(set(self.affected_entity_ids)):
            raise ValueError("External-update entity IDs must be unique.")
        if not isinstance(self.recorded_at, datetime):
            raise TypeError("External update timestamps must be datetime values.")
        if self.recorded_at.tzinfo is None or self.recorded_at.utcoffset() is None:
            raise ValueError("External update timestamps must include a timezone.")


@dataclass(frozen=True, slots=True)
class Dependency:
    id: str
    source_id: str
    target_id: str
    rationale: str
    direction: InfluenceDirection = InfluenceDirection.UNKNOWN
    conditions: tuple[str, ...] = ()
    evidence_references: tuple[str, ...] = ()
    claim_basis: ClaimBasis = ClaimBasis.HYPOTHETICAL
    uncertainty: UncertaintyType = UncertaintyType.MODEL
    # How severe the consequence would be if this specific dependency's effect
    # materializes — independent of how confident we are that it will. 0 is
    # negligible, 1 is severe. This is deliberately a separate axis from
    # claim_basis/uncertainty (which describe confidence): a long chain of
    # well-evidenced, low-uncertainty steps can still end in a severe outcome,
    # and a single speculative step can point at something catastrophic.
    # Scoring must not let one axis stand in for the other.
    severity: float = 0.5

    def __post_init__(self) -> None:
        if not isinstance(self.rationale, str) or not self.rationale.strip():
            raise ValueError("A dependency claim must include its rationale.")
        if not isinstance(self.conditions, tuple):
            raise TypeError("Dependency conditions must be immutable tuples.")
        if not isinstance(self.evidence_references, tuple):
            raise TypeError("Evidence references must be immutable tuples.")
        _validate_unit_interval("Dependency severity", self.severity)


@dataclass(frozen=True, slots=True)
class ProjectModelState:
    project_id: str
    state_id: str
    version: int
    assumptions: tuple[Assumption, ...]
    variables: tuple[Variable, ...]
    dependencies: tuple[Dependency, ...]
    consequences: tuple[Consequence, ...] = ()
    parent_state_id: str | None = None
    risk_assessments: tuple[RiskAssessment, ...] = ()
    external_updates: tuple[ExternalUpdate, ...] = ()
    evidence_sources: tuple[EvidenceSource, ...] = ()
    change_signals: tuple[ChangeSignal, ...] = ()
    response_actions: tuple[ResponseAction, ...] = ()
    future_scenarios: tuple[FutureScenario, ...] = ()
    historical_events: tuple[HistoricalEvent, ...] = ()
    bisociations: tuple[Bisociation, ...] = ()

    def __post_init__(self) -> None:
        if not self.project_id or not self.state_id:
            raise ValueError("Project and project-state IDs are required.")
        if self.version < 1:
            raise ValueError("Project-model version must be at least 1.")
        collections = (
            self.assumptions,
            self.variables,
            self.dependencies,
            self.consequences,
            self.risk_assessments,
            self.external_updates,
            self.evidence_sources,
            self.change_signals,
            self.response_actions,
            self.future_scenarios,
            self.historical_events,
            self.bisociations,
        )
        if any(not isinstance(collection, tuple) for collection in collections):
            raise TypeError("Project-model collections must be immutable tuples.")

        node_ids = [
            node.id
            for node in (*self.assumptions, *self.variables, *self.consequences)
        ]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("Project-model entity IDs must be unique.")

        dependency_ids = [dependency.id for dependency in self.dependencies]
        if len(dependency_ids) != len(set(dependency_ids)):
            raise ValueError("Dependency IDs must be unique.")
        risk_ids = [risk.id for risk in self.risk_assessments]
        if len(risk_ids) != len(set(risk_ids)):
            raise ValueError("Risk-assessment IDs must be unique.")
        update_ids = [update.id for update in self.external_updates]
        if len(update_ids) != len(set(update_ids)):
            raise ValueError("External-update IDs must be unique.")
        for label, items in (
            ("Evidence-source", self.evidence_sources),
            ("Change-signal", self.change_signals),
            ("Response-action", self.response_actions),
            ("Future-scenario", self.future_scenarios),
            ("Historical-event", self.historical_events),
            ("Bisociation", self.bisociations),
        ):
            item_ids = [item.id for item in items]
            if len(item_ids) != len(set(item_ids)):
                raise ValueError(f"{label} IDs must be unique.")

        known_node_ids = set(node_ids)
        for dependency in self.dependencies:
            if dependency.source_id not in known_node_ids:
                raise ValueError(
                    f"Dependency {dependency.id!r} references an unknown source."
                )
            if dependency.target_id not in known_node_ids:
                raise ValueError(
                    f"Dependency {dependency.id!r} references an unknown target."
                )
        for risk in self.risk_assessments:
            if not set(risk.related_entity_ids) <= known_node_ids:
                raise ValueError(
                    f"Risk assessment {risk.id!r} references an unknown entity."
                )
        for update in self.external_updates:
            if not set(update.affected_entity_ids) <= known_node_ids:
                raise ValueError(
                    f"External update {update.id!r} references an unknown entity."
                )
        for evidence in self.evidence_sources:
            referenced = {
                *evidence.supports_entity_ids,
                *evidence.contradicts_entity_ids,
            }
            if not referenced <= known_node_ids:
                raise ValueError(
                    f"Evidence source {evidence.id!r} references an unknown entity."
                )
        known_evidence_ids = {evidence.id for evidence in self.evidence_sources}
        for evidence in self.evidence_sources:
            conflicts = set(evidence.conflicts_with_source_ids)
            if evidence.id in conflicts:
                raise ValueError(
                    f"Evidence source {evidence.id!r} cannot conflict with itself."
                )
            if not conflicts <= known_evidence_ids:
                raise ValueError(
                    f"Evidence source {evidence.id!r} references unknown conflicts."
                )
        for signal in self.change_signals:
            if not set(signal.related_entity_ids) <= known_node_ids:
                raise ValueError(f"Change signal {signal.id!r} references an unknown entity.")
            if not set(signal.source_evidence_ids) <= known_evidence_ids:
                raise ValueError(f"Change signal {signal.id!r} references unknown evidence.")
        known_action_ids = {action.id for action in self.response_actions}
        for action in self.response_actions:
            if not set(action.related_entity_ids) <= known_node_ids:
                raise ValueError(f"Response action {action.id!r} references an unknown entity.")
        known_signal_ids = {signal.id for signal in self.change_signals}
        for scenario in self.future_scenarios:
            if not set(scenario.related_entity_ids) <= known_node_ids:
                raise ValueError(f"Future scenario {scenario.id!r} references an unknown entity.")
            if not set(scenario.action_ids) <= known_action_ids:
                raise ValueError(f"Future scenario {scenario.id!r} references an unknown action.")
        for event in self.historical_events:
            if not set(event.affected_entity_ids) <= known_node_ids:
                raise ValueError(f"Historical event {event.id!r} references an unknown entity.")
            if not set(event.known_signal_ids) <= known_signal_ids:
                raise ValueError(f"Historical event {event.id!r} references an unknown signal.")
        for bisociation in self.bisociations:
            if not set(bisociation.related_entity_ids) <= known_node_ids:
                raise ValueError(f"Bisociation {bisociation.id!r} references an unknown entity.")


@dataclass(frozen=True, slots=True)
class CounterfactualCommand:
    operation_id: str
    new_scenario_id: str
    new_state_id: str
    scenario_title: str
    target_id: str
    new_value: Scalar = None
    new_assumption_status: AssumptionStatus | None = None


@dataclass(frozen=True, slots=True)
class OperationRecord:
    operation_id: str
    source_state_id: str
    result_state_id: str
    command: CounterfactualCommand
    previous_value: Scalar | AssumptionStatus
    new_value: Scalar | AssumptionStatus


@dataclass(frozen=True, slots=True)
class ScenarioState:
    scenario_id: str
    state_id: str
    title: str
    project_state_id: str
    parent_state_id: str | None
    version: int
    assumption_status_overrides: tuple[tuple[str, AssumptionStatus], ...] = ()
    variable_overrides: tuple[tuple[str, Scalar], ...] = ()
    operation_history: tuple[OperationRecord, ...] = ()

    def __post_init__(self) -> None:
        if not self.scenario_id or not self.state_id or not self.project_state_id:
            raise ValueError("Scenario and referenced state IDs are required.")
        if self.version < 1:
            raise ValueError("Scenario version must be at least 1.")
        if not isinstance(self.assumption_status_overrides, tuple):
            raise TypeError("Assumption overrides must be immutable tuples.")
        if not isinstance(self.variable_overrides, tuple):
            raise TypeError("Variable overrides must be immutable tuples.")
        if not isinstance(self.operation_history, tuple):
            raise TypeError("Operation history must be an immutable tuple.")
        assumption_ids = [key for key, _ in self.assumption_status_overrides]
        variable_ids = [key for key, _ in self.variable_overrides]
        if len(assumption_ids) != len(set(assumption_ids)):
            raise ValueError("Assumption overrides must have unique IDs.")
        if len(variable_ids) != len(set(variable_ids)):
            raise ValueError("Variable overrides must have unique IDs.")
