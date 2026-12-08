from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace

from .models import (
    AssumptionStatus,
    CounterfactualCommand,
    Dependency,
    ExternalUpdate,
    OperationRecord,
    ProjectModelState,
    RiskStatus,
    Scalar,
    ScenarioState,
)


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
