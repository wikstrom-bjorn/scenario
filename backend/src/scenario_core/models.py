from __future__ import annotations

from dataclasses import dataclass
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

    def __post_init__(self) -> None:
        if not isinstance(self.rationale, str) or not self.rationale.strip():
            raise ValueError("A dependency claim must include its rationale.")
        if not isinstance(self.conditions, tuple):
            raise TypeError("Dependency conditions must be immutable tuples.")
        if not isinstance(self.evidence_references, tuple):
            raise TypeError("Evidence references must be immutable tuples.")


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
