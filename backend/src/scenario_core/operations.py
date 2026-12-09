from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from types import MappingProxyType

from .models import (
    AssumptionStatus,
    Bisociation,
    CounterfactualCommand,
    Dependency,
    ExternalUpdate,
    FutureScenario,
    HistoricalEvent,
    OperationRecord,
    ProjectModelState,
    RiskStatus,
    Scalar,
    ScenarioState,
)


def _frozen_weights(values: Mapping[str, float]) -> Mapping[str, float]:
    return MappingProxyType(dict(values))


def _assert_weights_sum_to_one(name: str, weights: Mapping[str, float]) -> None:
    total = sum(weights.values())
    if abs(total - 1.0) > 1e-9:
        raise ValueError(
            f"{name} must sum to 1.0, got {total!r} from {dict(weights)!r}."
        )


@dataclass(frozen=True, slots=True)
class ScoringWeights:
    """Centralizes every scoring constant used across confidence, severity,
    historical-transfer, bisociation and scenario-priority calculations.

    These weights are author judgment, not calibrated against measured
    outcomes. Keeping them in one overridable object (rather than scattered
    magic numbers) means a pilot can recalibrate scoring for its own domain
    without editing scenario_core source, and any ranking can be re-run under
    a different weight profile to check how much the result depends on the
    specific choice (see `assess_scenario_priority_sensitivity`).

    Each named weight group must sum to 1.0, enforced in `__post_init__`.
    """

    # Confidence weights for rank_impact_paths. These describe how much to
    # trust a claimed dependency link — they say nothing about how severe
    # the consequence would be if the link holds. Kept separate from
    # severity by design.
    claim_basis_weights: Mapping[str, float] = field(
        default_factory=lambda: _frozen_weights(
            {
                "evidence_supported": 0.95,
                "model_derived": 0.75,
                "expert_assessed": 0.65,
                "hypothetical": 0.35,
            }
        )
    )
    uncertainty_weights: Mapping[str, float] = field(
        default_factory=lambda: _frozen_weights(
            {
                "epistemic": 0.8,
                "aleatory": 0.85,
                "model": 0.7,
                "scenario": 0.75,
            }
        )
    )
    evidence_factor_with_reference: float = 1.0
    evidence_factor_unsubstantiated_claim: float = 0.8
    evidence_factor_unreferenced_evidence_basis: float = 0.4

    # Historical-transfer weights (assess_historical_transfer). Must sum to
    # 1.0 before the difference penalty is subtracted.
    historical_weights: Mapping[str, float] = field(
        default_factory=lambda: _frozen_weights(
            {
                "context": 0.2,
                "mechanism": 0.4,
                "organisation": 0.2,
                "technology": 0.2,
            }
        )
    )
    historical_difference_penalty: float = 0.2
    historical_transfer_threshold: float = 0.6
    historical_mechanism_threshold: float = 0.6

    # Bisociation weights (assess_bisociation). Must sum to 1.0.
    bisociation_weights: Mapping[str, float] = field(
        default_factory=lambda: _frozen_weights(
            {
                "novelty": 0.2,
                "mechanism_plausibility": 0.25,
                "evidence_support": 0.2,
                "potential_impact": 0.25,
                "bridge_closure": 0.1,
            }
        )
    )
    bisociation_ready_threshold: float = 0.6
    bisociation_plausibility_threshold: float = 0.6
    bisociation_evidence_threshold: float = 0.4

    # Scenario-priority weights (prioritize_future_scenarios). Must sum to
    # 1.0. Confidence and severity are separate components so a long,
    # low-confidence chain cannot silently stand in for "low severity" or
    # vice versa.
    priority_weights: Mapping[str, float] = field(
        default_factory=lambda: _frozen_weights(
            {
                "confidence": 0.3,
                "severity": 0.1,
                "risk": 0.2,
                "horizon": 0.2,
                "action": 0.1,
                "observability": 0.1,
            }
        )
    )
    risk_factor_saturation_count: int = 3
    horizon_weights: Mapping[str, float] = field(
        default_factory=lambda: _frozen_weights(
            {
                "immediate": 1.0,
                "six_months": 0.9,
                "one_year": 0.75,
                "three_years": 0.5,
                "ten_years": 0.25,
            }
        )
    )
    observability_weight_when: float = 1.0
    observability_weight_if: float = 0.5

    def __post_init__(self) -> None:
        _assert_weights_sum_to_one("historical_weights", self.historical_weights)
        _assert_weights_sum_to_one("bisociation_weights", self.bisociation_weights)
        _assert_weights_sum_to_one("priority_weights", self.priority_weights)


DEFAULT_SCORING_WEIGHTS = ScoringWeights()


@dataclass(frozen=True, slots=True)
class ImpactPath:
    target_id: str
    node_path: tuple[str, ...]
    dependencies: tuple[Dependency, ...]

    @property
    def dependency_ids(self) -> tuple[str, ...]:
        return tuple(dependency.id for dependency in self.dependencies)

    @property
    def explanations(self) -> tuple[str, ...]:
        return tuple(dependency.rationale for dependency in self.dependencies)


@dataclass(frozen=True, slots=True)
class ImpactReport:
    source_id: str
    paths: tuple[ImpactPath, ...]

    @property
    def affected_node_ids(self) -> tuple[str, ...]:
        return tuple(path.target_id for path in self.paths)


@dataclass(frozen=True, slots=True)
class EvidenceAssessment:
    entity_id: str
    balance: float
    strength: float
    supporting_source_ids: tuple[str, ...]
    contradicting_source_ids: tuple[str, ...]
    conflicting_source_count: int


@dataclass(frozen=True, slots=True)
class RankedImpactPath:
    path: ImpactPath
    # confidence_index: how much to trust that this chain of claimed
    # dependencies actually holds. Decays with chain length by design — more
    # links means more places the claim could be wrong.
    confidence_index: float
    # severity_index: how bad the outcome would be if the chain does hold,
    # independent of how confident we are. Does not decay with chain length —
    # a severe outcome at the end of a long chain is still severe.
    severity_index: float
    # impact_index: confidence_index * severity_index. A single risk-style
    # number for sorting, but never the only number shown to a reviewer —
    # the two components above must stay visible alongside it.
    impact_index: float
    basis: tuple[str, ...]
    uncertainty: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class HistoricalTransferAssessment:
    event: HistoricalEvent
    score: float
    transferable: bool
    component_scores: tuple[tuple[str, float], ...]
    # False when no explicit similarity assessment was supplied and the
    # score was computed from neutral placeholder values (see
    # build_decision_brief). A report must not present a defaulted score the
    # same way as a human- or model-reviewed one.
    assessed: bool = True


@dataclass(frozen=True, slots=True)
class BisociationAssessment:
    bisociation: Bisociation
    score: float
    ready_for_review: bool
    component_scores: tuple[tuple[str, float], ...]


@dataclass(frozen=True, slots=True)
class PrioritizedScenario:
    scenario: FutureScenario
    priority_index: float
    confidence_index: float
    severity_index: float
    affected_entity_ids: tuple[str, ...]
    affected_risk_ids: tuple[str, ...]
    action_coverage: bool


@dataclass(frozen=True, slots=True)
class ScenarioPrioritySensitivity:
    """Shows whether a scenario's rank is an artifact of the specific
    priority-weight choice in `ScoringWeights`, or holds under reasonable
    variation. Produced by `assess_scenario_priority_sensitivity`.
    """

    scenario_id: str
    baseline_priority_index: float
    baseline_rank: int
    priority_index_range: tuple[float, float]
    rank_range: tuple[int, int]
    rank_is_stable: bool


@dataclass(frozen=True, slots=True)
class DecisionBrief:
    project_state_id: str
    source_id: str
    ranked_paths: tuple[RankedImpactPath, ...]
    evidence_assessments: tuple[EvidenceAssessment, ...]
    prioritized_scenarios: tuple[PrioritizedScenario, ...]
    historical_assessments: tuple[HistoricalTransferAssessment, ...]
    bisociation_assessments: tuple[BisociationAssessment, ...]


@dataclass(frozen=True, slots=True)
class CounterfactualResult:
    state: ScenarioState
    impact: ImpactReport
    operation: OperationRecord


@dataclass(frozen=True, slots=True)
class AssumptionChange:
    assumption_id: str
    baseline_status: AssumptionStatus
    alternative_status: AssumptionStatus


@dataclass(frozen=True, slots=True)
class VariableChange:
    variable_id: str
    baseline_value: Scalar
    alternative_value: Scalar


@dataclass(frozen=True, slots=True)
class ScenarioComparison:
    baseline_scenario_id: str
    alternative_scenario_id: str
    changed_assumptions: tuple[AssumptionChange, ...]
    changed_variables: tuple[VariableChange, ...]


@dataclass(frozen=True, slots=True)
class ExternalUpdateImpact:
    update_id: str
    direct_entity_ids: tuple[str, ...]
    affected_entity_ids: tuple[str, ...]
    paths: tuple[ImpactPath, ...]
    affected_risk_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ExternalUpdateResult:
    state: ProjectModelState
    impact: ExternalUpdateImpact


def create_baseline_scenario(
    project_state: ProjectModelState,
    *,
    scenario_id: str,
    state_id: str,
    title: str = "Baseline",
) -> ScenarioState:
    return ScenarioState(
        scenario_id=scenario_id,
        state_id=state_id,
        title=title,
        project_state_id=project_state.state_id,
        parent_state_id=None,
        version=1,
    )


def trace_impacts(project_state: ProjectModelState, source_id: str) -> ImpactReport:
    known_ids = {
        node.id
        for node in (
            *project_state.assumptions,
            *project_state.variables,
            *project_state.consequences,
        )
    }
    if source_id not in known_ids:
        raise ValueError(f"Unknown impact source {source_id!r}.")

    outgoing: dict[str, list[Dependency]] = {}
    for dependency in project_state.dependencies:
        outgoing.setdefault(dependency.source_id, []).append(dependency)
    for dependencies in outgoing.values():
        dependencies.sort(key=lambda item: (item.target_id, item.id))

    queue = deque([(source_id, (source_id,), ())])
    visited = {source_id}
    paths: list[ImpactPath] = []

    while queue:
        current_id, node_path, path_dependencies = queue.popleft()
        for dependency in outgoing.get(current_id, []):
            target_id = dependency.target_id
            if target_id in visited:
                continue
            visited.add(target_id)
            next_nodes = (*node_path, target_id)
            next_dependencies = (*path_dependencies, dependency)
            paths.append(
                ImpactPath(
                    target_id=target_id,
                    node_path=next_nodes,
                    dependencies=next_dependencies,
                )
            )
            queue.append((target_id, next_nodes, next_dependencies))

    return ImpactReport(source_id=source_id, paths=tuple(paths))


def assess_evidence(
    project_state: ProjectModelState, entity_id: str
) -> EvidenceAssessment:
    known_ids = {
        node.id
        for node in (
            *project_state.assumptions,
            *project_state.variables,
            *project_state.consequences,
        )
    }
    if entity_id not in known_ids:
        raise ValueError(f"Unknown evidence target {entity_id!r}.")

    supporting: list[tuple[str, float]] = []
    contradicting: list[tuple[str, float]] = []
    for source in project_state.evidence_sources:
        weight = source.relevance * source.reliability * source.methodological_quality
        if entity_id in source.supports_entity_ids:
            supporting.append((source.id, weight))
        if entity_id in source.contradicts_entity_ids:
            contradicting.append((source.id, weight))

    support_weight = sum(weight for _, weight in supporting)
    contradiction_weight = sum(weight for _, weight in contradicting)
    total_weight = support_weight + contradiction_weight
    balance = (
        (support_weight - contradiction_weight) / total_weight
        if total_weight
        else 0.0
    )
    candidate_ids = {
        source_id for source_id, _ in (*supporting, *contradicting)
    }
    conflict_count = sum(
        bool(candidate_ids.intersection(source.conflicts_with_source_ids))
        for source in project_state.evidence_sources
        if source.id in candidate_ids
    )
    return EvidenceAssessment(
        entity_id=entity_id,
        balance=balance,
        strength=min(1.0, total_weight),
        supporting_source_ids=tuple(source_id for source_id, _ in supporting),
        contradicting_source_ids=tuple(source_id for source_id, _ in contradicting),
        conflicting_source_count=conflict_count,
    )


def rank_impact_paths(
    report: ImpactReport, *, weights: ScoringWeights = DEFAULT_SCORING_WEIGHTS
) -> tuple[RankedImpactPath, ...]:
    ranked = []
    for path in report.paths:
        confidence = 1.0
        for dependency in path.dependencies:
            if dependency.evidence_references:
                evidence_factor = weights.evidence_factor_with_reference
            elif dependency.claim_basis.value != "evidence_supported":
                evidence_factor = weights.evidence_factor_unsubstantiated_claim
            else:
                # Claims "evidence_supported" but cites no evidence — treat
                # that inconsistency as a stronger penalty than an honestly
                # unsubstantiated claim of a lower basis.
                evidence_factor = weights.evidence_factor_unreferenced_evidence_basis
            confidence *= (
                weights.claim_basis_weights[dependency.claim_basis.value]
                * weights.uncertainty_weights[dependency.uncertainty.value]
                * evidence_factor
            )
        # Severity does not decay with chain length: we take the worst
        # (maximum) severity among the dependencies on the path, so a severe
        # outcome several links away is not hidden just because confidence
        # in the chain is lower.
        severity = (
            max(dependency.severity for dependency in path.dependencies)
            if path.dependencies
            else 0.5
        )
        ranked.append(
            RankedImpactPath(
                path=path,
                confidence_index=confidence,
                severity_index=severity,
                impact_index=confidence * severity,
                basis=tuple(
                    dependency.claim_basis.value for dependency in path.dependencies
                ),
                uncertainty=tuple(
                    dependency.uncertainty.value for dependency in path.dependencies
                ),
            )
        )
    return tuple(sorted(ranked, key=lambda item: item.impact_index, reverse=True))


def assess_historical_transfer(
    event: HistoricalEvent,
    *,
    context_similarity: float,
    mechanism_similarity: float,
    organisational_similarity: float,
    technological_similarity: float,
    documented_difference: float,
    weights: ScoringWeights = DEFAULT_SCORING_WEIGHTS,
    assessed: bool = True,
) -> HistoricalTransferAssessment:
    components = (
        ("context", context_similarity),
        ("mechanism", mechanism_similarity),
        ("organisation", organisational_similarity),
        ("technology", technological_similarity),
        ("difference", documented_difference),
    )
    for name, value in components:
        if not 0 <= value <= 1:
            raise ValueError(f"Historical {name} score must be between 0 and 1.")
    hw = weights.historical_weights
    score = (
        hw["context"] * context_similarity
        + hw["mechanism"] * mechanism_similarity
        + hw["organisation"] * organisational_similarity
        + hw["technology"] * technological_similarity
        - weights.historical_difference_penalty * documented_difference
    )
    normalized = max(0.0, min(1.0, score))
    return HistoricalTransferAssessment(
        event=event,
        score=normalized,
        transferable=(
            normalized >= weights.historical_transfer_threshold
            and mechanism_similarity >= weights.historical_mechanism_threshold
        ),
        component_scores=components,
        assessed=assessed,
    )


def assess_bisociation(
    bisociation: Bisociation, *, weights: ScoringWeights = DEFAULT_SCORING_WEIGHTS
) -> BisociationAssessment:
    bw = weights.bisociation_weights
    components = (
        ("novelty", bisociation.novelty),
        ("mechanism_plausibility", bisociation.mechanism_plausibility),
        ("evidence_support", bisociation.evidence_support),
        ("potential_impact", bisociation.potential_impact),
        ("bridge_closure", 1 - bisociation.distance_without_bridge),
    )
    score = sum(bw[name] * value for name, value in components)
    return BisociationAssessment(
        bisociation=bisociation,
        score=score,
        ready_for_review=bisociation.approval_status.value == "proposed"
        and score >= weights.bisociation_ready_threshold
        and bisociation.mechanism_plausibility
        >= weights.bisociation_plausibility_threshold
        and bisociation.evidence_support >= weights.bisociation_evidence_threshold,
        component_scores=components,
    )


def prioritize_future_scenarios(
    project_state: ProjectModelState,
    *,
    weights: ScoringWeights = DEFAULT_SCORING_WEIGHTS,
) -> tuple[PrioritizedScenario, ...]:
    known_action_ids = {action.id for action in project_state.response_actions}
    risk_results: list[PrioritizedScenario] = []
    for scenario in project_state.future_scenarios:
        affected: dict[str, None] = {}
        confidence_indices = []
        severity_indices = []
        for entity_id in scenario.related_entity_ids:
            affected[entity_id] = None
            report = trace_impacts(project_state, entity_id)
            for ranked in rank_impact_paths(report, weights=weights):
                affected[ranked.path.target_id] = None
                confidence_indices.append(ranked.confidence_index)
                severity_indices.append(ranked.severity_index)
        affected_ids = tuple(affected)
        affected_set = set(affected_ids)
        affected_risks = tuple(
            risk.id
            for risk in project_state.risk_assessments
            if affected_set.intersection(risk.related_entity_ids)
        )
        has_action = (
            bool(scenario.action_ids)
            and set(scenario.action_ids) <= known_action_ids
        )
        confidence = max(confidence_indices) if confidence_indices else 0.0
        severity = max(severity_indices) if severity_indices else 0.0
        risk_factor = min(
            1.0, len(affected_risks) / weights.risk_factor_saturation_count
        )
        action_factor = 1.0 if has_action else 0.0
        horizon_weight = weights.horizon_weights[scenario.horizon.value]
        observability_factor = (
            weights.observability_weight_when
            if scenario.kind.value == "when"
            else weights.observability_weight_if
        )
        pw = weights.priority_weights
        priority = (
            pw["confidence"] * confidence
            + pw["severity"] * severity
            + pw["risk"] * risk_factor
            + pw["horizon"] * horizon_weight
            + pw["action"] * action_factor
            + pw["observability"] * observability_factor
        )
        risk_results.append(
            PrioritizedScenario(
                scenario=scenario,
                priority_index=priority,
                confidence_index=confidence,
                severity_index=severity,
                affected_entity_ids=affected_ids,
                affected_risk_ids=affected_risks,
                action_coverage=has_action,
            )
        )
    return tuple(
        sorted(risk_results, key=lambda item: item.priority_index, reverse=True)
    )


def _perturbed_priority_weight_profiles(
    base_weights: Mapping[str, float], perturbation: float
) -> tuple[Mapping[str, float], ...]:
    """Builds one alternative weight profile per priority-weight component,
    in both directions: that component's weight is shifted by
    `perturbation` (clamped to stay in [0, 1]), and the remaining
    components are rescaled proportionally so the group still sums to 1.0.

    Deterministic and reproducible by construction — no randomness, so the
    same project model always yields the same sensitivity assessment.
    """
    keys = tuple(base_weights)
    profiles = []
    for key in keys:
        for direction in (1, -1):
            adjusted = dict(base_weights)
            new_value = max(0.0, min(1.0, adjusted[key] + direction * perturbation))
            remaining_keys = [k for k in keys if k != key]
            remaining_total = sum(adjusted[k] for k in remaining_keys)
            scale_target = 1.0 - new_value
            if remaining_total > 0:
                scale = scale_target / remaining_total
                for k in remaining_keys:
                    adjusted[k] = adjusted[k] * scale
            adjusted[key] = new_value
            profiles.append(_frozen_weights(adjusted))
    return tuple(profiles)


def assess_scenario_priority_sensitivity(
    project_state: ProjectModelState,
    *,
    weights: ScoringWeights = DEFAULT_SCORING_WEIGHTS,
    perturbation: float = 0.2,
) -> tuple[ScenarioPrioritySensitivity, ...]:
    """Re-ranks future scenarios under a deterministic set of alternative
    priority-weight profiles (each weight component shifted up or down by
    `perturbation` and the rest rescaled to compensate) and reports how much
    each scenario's priority and rank move.

    This exists because `ScoringWeights` values are author judgment, not
    calibrated against measured outcomes — a ranking that only holds for one
    specific weight choice is weaker evidence than one that holds across
    reasonable variation. `rank_is_stable=False` is a signal to read that
    scenario's priority as fragile, not as a settled conclusion.
    """
    baseline = prioritize_future_scenarios(project_state, weights=weights)
    baseline_rank = {
        item.scenario.id: rank for rank, item in enumerate(baseline, start=1)
    }
    priority_tracks: dict[str, list[float]] = {
        item.scenario.id: [item.priority_index] for item in baseline
    }
    rank_tracks: dict[str, list[int]] = {
        item.scenario.id: [baseline_rank[item.scenario.id]] for item in baseline
    }

    profiles = _perturbed_priority_weight_profiles(
        weights.priority_weights, perturbation
    )
    for profile in profiles:
        variant_weights = replace(weights, priority_weights=profile)
        variant = prioritize_future_scenarios(project_state, weights=variant_weights)
        variant_rank = {
            item.scenario.id: rank for rank, item in enumerate(variant, start=1)
        }
        for item in variant:
            priority_tracks[item.scenario.id].append(item.priority_index)
            rank_tracks[item.scenario.id].append(variant_rank[item.scenario.id])

    assessments = [
        ScenarioPrioritySensitivity(
            scenario_id=scenario_id,
            baseline_priority_index=priority_tracks[scenario_id][0],
            baseline_rank=rank_tracks[scenario_id][0],
            priority_index_range=(
                min(priority_tracks[scenario_id]),
                max(priority_tracks[scenario_id]),
            ),
            rank_range=(
                min(rank_tracks[scenario_id]),
                max(rank_tracks[scenario_id]),
            ),
            rank_is_stable=(
                min(rank_tracks[scenario_id]) == max(rank_tracks[scenario_id])
            ),
        )
        for scenario_id in priority_tracks
    ]
    return tuple(
        sorted(assessments, key=lambda item: item.baseline_priority_index, reverse=True)
    )


def build_decision_brief(
    project_state: ProjectModelState,
    source_id: str,
    *,
    historical_scores: dict[str, dict[str, float]] | None = None,
    weights: ScoringWeights = DEFAULT_SCORING_WEIGHTS,
) -> DecisionBrief:
    report = trace_impacts(project_state, source_id)
    entity_ids = dict.fromkeys(report.affected_node_ids)
    entity_ids[source_id] = None
    evidence = tuple(assess_evidence(project_state, entity_id) for entity_id in entity_ids)
    historical_scores = historical_scores or {}
    historical = []
    for event in project_state.historical_events:
        assessed = event.id in historical_scores
        scores = historical_scores.get(
            event.id,
            {
                "context_similarity": 0.5,
                "mechanism_similarity": 0.5,
                "organisational_similarity": 0.5,
                "technological_similarity": 0.5,
                "documented_difference": 0.5,
            },
        )
        historical.append(
            assess_historical_transfer(
                event, **scores, weights=weights, assessed=assessed
            )
        )
    return DecisionBrief(
        project_state_id=project_state.state_id,
        source_id=source_id,
        ranked_paths=rank_impact_paths(report, weights=weights),
        evidence_assessments=evidence,
        prioritized_scenarios=prioritize_future_scenarios(project_state, weights=weights),
        historical_assessments=tuple(historical),
        bisociation_assessments=tuple(
            assess_bisociation(item, weights=weights)
            for item in project_state.bisociations
        ),
    )


def record_external_update(
    project_state: ProjectModelState,
    update: ExternalUpdate,
    *,
    new_state_id: str,
) -> ExternalUpdateResult:
    if not new_state_id or new_state_id == project_state.state_id:
        raise ValueError("An external update must create a new project-model state.")
    if any(item.id == update.id for item in project_state.external_updates):
        raise ValueError(f"External update ID {update.id!r} already exists.")

    known_entity_ids = {
        node.id
        for node in (
            *project_state.assumptions,
            *project_state.variables,
            *project_state.consequences,
        )
    }
    unknown_entity_ids = set(update.affected_entity_ids) - known_entity_ids
    if unknown_entity_ids:
        raise ValueError(
            f"External update references unknown entities: "
            f"{', '.join(sorted(unknown_entity_ids))}."
        )

    paths = tuple(
        path
        for entity_id in update.affected_entity_ids
        for path in trace_impacts(project_state, entity_id).paths
    )
    affected_entity_ids = tuple(
        dict.fromkeys(
            (*update.affected_entity_ids, *(path.target_id for path in paths))
        )
    )
    affected_entities = set(affected_entity_ids)
    affected_risk_ids = tuple(
        risk.id
        for risk in project_state.risk_assessments
        if affected_entities.intersection(risk.related_entity_ids)
    )
    affected_risks = set(affected_risk_ids)
    risk_assessments = tuple(
        replace(risk, status=RiskStatus.NEEDS_REVIEW)
        if risk.id in affected_risks
        else risk
        for risk in project_state.risk_assessments
    )

    state = replace(
        project_state,
        state_id=new_state_id,
        version=project_state.version + 1,
        parent_state_id=project_state.state_id,
        risk_assessments=risk_assessments,
        external_updates=(*project_state.external_updates, update),
    )
    return ExternalUpdateResult(
        state=state,
        impact=ExternalUpdateImpact(
            update_id=update.id,
            direct_entity_ids=update.affected_entity_ids,
            affected_entity_ids=affected_entity_ids,
            paths=paths,
            affected_risk_ids=affected_risk_ids,
        ),
    )


def review_risk_assessment(
    project_state: ProjectModelState,
    *,
    risk_id: str,
    status: RiskStatus,
    review_note: str,
    new_state_id: str,
    mitigation: str | None = None,
    residual_risk: str | None = None,
) -> ProjectModelState:
    if not new_state_id or new_state_id == project_state.state_id:
        raise ValueError("A risk review must create a new project-model state.")
    if not review_note.strip():
        raise ValueError("A risk review must include a note.")
    if status in (RiskStatus.UNASSESSED, RiskStatus.NEEDS_REVIEW):
        raise ValueError("A completed review requires a final risk status.")
    if status is RiskStatus.MITIGATED and not (mitigation and mitigation.strip()):
        raise ValueError("Mitigated risks must record the mitigation.")
    if status is RiskStatus.ACCEPTED and not (
        residual_risk and residual_risk.strip()
    ):
        raise ValueError("Accepted risks must record the residual risk.")

    if not any(risk.id == risk_id for risk in project_state.risk_assessments):
        raise ValueError(f"Unknown risk assessment {risk_id!r}.")

    risk_assessments = tuple(
        replace(
            risk,
            status=status,
            review_note=review_note,
            mitigation=mitigation,
            residual_risk=residual_risk,
        )
        if risk.id == risk_id
        else risk
        for risk in project_state.risk_assessments
    )
    return replace(
        project_state,
        state_id=new_state_id,
        version=project_state.version + 1,
        parent_state_id=project_state.state_id,
        risk_assessments=risk_assessments,
    )


def apply_counterfactual(
    source: ScenarioState,
    project_state: ProjectModelState,
    command: CounterfactualCommand,
) -> CounterfactualResult:
    if source.project_state_id != project_state.state_id:
        raise ValueError("Scenario and project-model state versions do not match.")
    if command.new_state_id == source.state_id:
        raise ValueError("A new counterfactual must create a new state ID.")
    if command.new_scenario_id == source.scenario_id:
        raise ValueError("A counterfactual branch must have a new scenario ID.")
    if any(
        operation.operation_id == command.operation_id
        for operation in source.operation_history
    ):
        raise ValueError(f"Operation ID {command.operation_id!r} already exists.")

    assumption = next(
        (item for item in project_state.assumptions if item.id == command.target_id),
        None,
    )
    variable = next(
        (item for item in project_state.variables if item.id == command.target_id),
        None,
    )
    if (assumption is None) == (variable is None):
        raise ValueError(f"Counterfactual target {command.target_id!r} is not unique.")

    assumption_overrides = dict(source.assumption_status_overrides)
    variable_overrides = dict(source.variable_overrides)

    if assumption is not None:
        if command.new_assumption_status is None or command.new_value is not None:
            raise ValueError("Assumption changes require a status and no variable value.")
        previous_value: Scalar | AssumptionStatus = assumption_overrides.get(
            assumption.id, assumption.status
        )
        new_value: Scalar | AssumptionStatus = command.new_assumption_status
        if previous_value == new_value:
            raise ValueError("Counterfactual would not change the assumption.")
        assumption_overrides[assumption.id] = command.new_assumption_status
    else:
        if command.new_assumption_status is not None:
            raise ValueError("Variable changes cannot set an assumption status.")
        if variable is None:
            raise ValueError(f"Unknown counterfactual target {command.target_id!r}.")
        previous_value = variable_overrides.get(variable.id, variable.value)
        new_value = command.new_value
        if previous_value == new_value:
            raise ValueError("Counterfactual would not change the variable.")
        variable_overrides[variable.id] = command.new_value

    record = OperationRecord(
        operation_id=command.operation_id,
        source_state_id=source.state_id,
        result_state_id=command.new_state_id,
        command=command,
        previous_value=previous_value,
        new_value=new_value,
    )
    state = ScenarioState(
        scenario_id=command.new_scenario_id,
        state_id=command.new_state_id,
        title=command.scenario_title,
        project_state_id=source.project_state_id,
        parent_state_id=source.state_id,
        version=1,
        assumption_status_overrides=tuple(sorted(assumption_overrides.items())),
        variable_overrides=tuple(sorted(variable_overrides.items())),
        operation_history=(*source.operation_history, record),
    )
    return CounterfactualResult(
        state=state,
        impact=trace_impacts(project_state, command.target_id),
        operation=record,
    )


def challenge_assumption(
    source: ScenarioState,
    project_state: ProjectModelState,
    *,
    operation_id: str,
    new_scenario_id: str,
    new_state_id: str,
    assumption_id: str,
    status: AssumptionStatus = AssumptionStatus.CHALLENGED,
    title: str = "Counterfactual branch",
) -> CounterfactualResult:
    return apply_counterfactual(
        source,
        project_state,
        CounterfactualCommand(
            operation_id=operation_id,
            new_scenario_id=new_scenario_id,
            new_state_id=new_state_id,
            scenario_title=title,
            target_id=assumption_id,
            new_assumption_status=status,
        ),
    )


def modify_variable(
    source: ScenarioState,
    project_state: ProjectModelState,
    *,
    operation_id: str,
    new_scenario_id: str,
    new_state_id: str,
    variable_id: str,
    value: Scalar,
    title: str = "Variable change branch",
) -> CounterfactualResult:
    return apply_counterfactual(
        source,
        project_state,
        CounterfactualCommand(
            operation_id=operation_id,
            new_scenario_id=new_scenario_id,
            new_state_id=new_state_id,
            scenario_title=title,
            target_id=variable_id,
            new_value=value,
        ),
    )


def compare_scenarios(
    baseline: ScenarioState,
    alternative: ScenarioState,
    project_state: ProjectModelState,
) -> ScenarioComparison:
    if baseline.project_state_id != alternative.project_state_id:
        raise ValueError("Scenarios must share a project-model state to be compared.")
    if baseline.project_state_id != project_state.state_id:
        raise ValueError("Scenario and project-model state versions do not match.")

    baseline_assumptions = dict(baseline.assumption_status_overrides)
    alternative_assumptions = dict(alternative.assumption_status_overrides)
    assumption_changes = tuple(
        AssumptionChange(
            assumption_id=assumption.id,
            baseline_status=baseline_assumptions.get(assumption.id, assumption.status),
            alternative_status=alternative_assumptions.get(
                assumption.id, assumption.status
            ),
        )
        for assumption in project_state.assumptions
        if baseline_assumptions.get(assumption.id, assumption.status)
        != alternative_assumptions.get(assumption.id, assumption.status)
    )

    baseline_variables = dict(baseline.variable_overrides)
    alternative_variables = dict(alternative.variable_overrides)
    variable_changes = tuple(
        VariableChange(
            variable_id=variable.id,
            baseline_value=baseline_variables.get(variable.id, variable.value),
            alternative_value=alternative_variables.get(variable.id, variable.value),
        )
        for variable in project_state.variables
        if baseline_variables.get(variable.id, variable.value)
        != alternative_variables.get(variable.id, variable.value)
    )

    return ScenarioComparison(
        baseline_scenario_id=baseline.scenario_id,
        alternative_scenario_id=alternative.scenario_id,
        changed_assumptions=assumption_changes,
        changed_variables=variable_changes,
    )


def replay_operation_chain(
    baseline: ScenarioState,
    project_state: ProjectModelState,
    operations: tuple[OperationRecord, ...],
) -> ScenarioState:
    current = baseline
    for expected in operations:
        if expected.source_state_id != current.state_id:
            raise ValueError("Operation chain does not continue from the current state.")
        replayed = apply_counterfactual(current, project_state, expected.command)
        if replayed.operation != expected:
            raise ValueError("Replayed operation does not match its recorded result.")
        current = replayed.state
    return current
