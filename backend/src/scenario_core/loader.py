"""Reads and writes ProjectModelState as a human-authored TOML project
definition.

TOML (not YAML or JSON) was chosen deliberately: `tomllib` is in the Python
3.11+ standard library (the project's own floor — see pyproject.toml), so
reading adds no new dependency, and TOML's native datetime and array-of-tables
syntax map directly onto this project's dataclasses and their tuple fields.
Writing uses `tomli-w`, a small, dependency-free companion to `tomllib` from
the same TOML implementation lineage, rather than a hand-rolled serializer —
getting string escaping and datetime formatting wrong in bespoke code is an
easy way to silently corrupt a project file.

Loading is intentionally mechanical: it converts TOML tables into the
existing dataclasses from `models.py` and lets their own `__post_init__`
validation do the real work. It does not invent defaults beyond what the
dataclasses themselves already default, and it does not silently drop or
rename fields.
"""

from __future__ import annotations

import tomllib
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import tomli_w

from .fria import FriaElement, FriaRecord, validate_fria_references
from .models import (
    ApprovalStatus,
    Assumption,
    AssumptionStatus,
    Bisociation,
    ChangeSignal,
    ClaimBasis,
    Consequence,
    Dependency,
    EvidenceKind,
    EvidenceSource,
    ExternalUpdate,
    FutureScenario,
    HistoricalEvent,
    InfluenceDirection,
    ProjectModelState,
    ResponseAction,
    RiskAssessment,
    RiskStatus,
    ScenarioKind,
    TimeHorizon,
    UncertaintyType,
    Variable,
)


class ProjectLoadError(ValueError):
    """A TOML project definition could not be turned into a ProjectModelState.

    Wraps the underlying dataclass validation error with the TOML table and
    entry ID that caused it, since a bare __post_init__ error does not say
    which [[table]] entry in the file was the problem.
    """


def _as_tuple(value: Any, *, field_name: str) -> tuple[Any, ...]:
    if value is None:
        return ()
    if isinstance(value, tuple):
        return value
    if not isinstance(value, list):
        raise TypeError(
            f"{field_name!r} must be an array in TOML, got {type(value).__name__}."
        )
    return tuple(value)


def _as_datetime(value: Any, *, field_name: str) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError as error:
            raise ValueError(
                f"{field_name!r} is not a valid ISO-8601 datetime: {value!r}."
            ) from error
    raise TypeError(
        f"{field_name!r} must be a TOML datetime or an ISO-8601 string, "
        f"got {type(value).__name__}."
    )


def _build(
    table_name: str,
    cls: type,
    raw: Mapping[str, Any],
    *,
    enum_fields: Mapping[str, type] | None = None,
    tuple_fields: tuple[str, ...] = (),
    datetime_fields: tuple[str, ...] = (),
) -> Any:
    identifier = raw.get("id", "<no id>")
    try:
        data = dict(raw)
        if table_name == "variables" and "value_is_none" in data:
            if data.pop("value_is_none") is not True or "value" in data:
                raise ValueError("value_is_none must be true and cannot accompany value.")
            data["value"] = None
        for field_name, enum_cls in (enum_fields or {}).items():
            if field_name in data:
                if not isinstance(data[field_name], str):
                    raise TypeError(f"{field_name} must be a string enum value.")
                data[field_name] = enum_cls(data[field_name])
        for field_name in tuple_fields:
            if field_name in data:
                data[field_name] = _as_tuple(data[field_name], field_name=field_name)
        for field_name in datetime_fields:
            if field_name in data:
                data[field_name] = _as_datetime(data[field_name], field_name=field_name)
        return cls(**data)
    except (TypeError, ValueError) as error:
        raise ProjectLoadError(
            f"[[{table_name}]] entry {identifier!r}: {error}"
        ) from error


def load_project_from_toml(path: str | Path) -> ProjectModelState:
    """Parses a TOML project definition into a validated ProjectModelState.

    Raises ProjectLoadError (with the offending table and entry ID) if a
    section is malformed, and whatever ValueError/TypeError
    ProjectModelState.__post_init__ raises if the assembled model is
    internally inconsistent (e.g. a dependency referencing an unknown
    entity) — that cross-entity validation is intentionally left to the
    dataclass itself rather than duplicated here.
    """
    path = Path(path)
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise ProjectLoadError(f"{path}: invalid TOML: {error}") from error
    allowed_sections = {
        "project", "assumptions", "variables", "consequences", "dependencies",
        "evidence_sources", "change_signals", "response_actions", "future_scenarios",
        "historical_events", "bisociations", "risk_assessments", "external_updates",
        "fria",
    }
    unknown_sections = set(data) - allowed_sections
    if unknown_sections:
        raise ProjectLoadError(f"{path}: unknown sections: {', '.join(sorted(unknown_sections))}.")

    project = data.get("project")
    if not isinstance(project, dict) or not project.get("project_id") or not project.get("state_id"):
        raise ProjectLoadError(
            f"{path}: a [project] table with project_id and state_id is required."
        )
    unknown_project = set(project) - {"project_id", "state_id", "version", "parent_state_id", "review_status"}
    if unknown_project:
        raise ProjectLoadError(f"{path}: unknown [project] fields: {', '.join(sorted(unknown_project))}.")
    if project.get("review_status") == "draft":
        raise ProjectLoadError(
            f"{path}: draft requires human review; correct the model and set "
            "[project] review_status = 'approved' before analysis."
        )
    if project.get("review_status") != "approved":
        raise ProjectLoadError(
            f"{path}: [project] review_status must be 'approved' after human review."
        )
    for section in allowed_sections - {"project", "fria"}:
        entries = data.get(section, [])
        if not isinstance(entries, list) or not all(isinstance(item, dict) for item in entries):
            raise ProjectLoadError(f"{path}: {section} must be an array of tables.")

    assumptions = tuple(
        _build("assumptions", Assumption, item, enum_fields={"status": AssumptionStatus})
        for item in data.get("assumptions", [])
    )
    variables = tuple(
        _build("variables", Variable, item) for item in data.get("variables", [])
    )
    consequences = tuple(
        _build(
            "consequences", Consequence, item,
            enum_fields={"uncertainty": UncertaintyType},
        )
        for item in data.get("consequences", [])
    )
    dependencies = tuple(
        _build(
            "dependencies", Dependency, item,
            enum_fields={
                "direction": InfluenceDirection,
                "claim_basis": ClaimBasis,
                "uncertainty": UncertaintyType,
            },
            tuple_fields=("conditions", "evidence_references"),
        )
        for item in data.get("dependencies", [])
    )
    evidence_sources = tuple(
        _build(
            "evidence_sources", EvidenceSource, item,
            enum_fields={"kind": EvidenceKind},
            tuple_fields=(
                "supports_entity_ids",
                "contradicts_entity_ids",
                "conflicts_with_source_ids",
            ),
            datetime_fields=("published_at", "retrieved_at"),
        )
        for item in data.get("evidence_sources", [])
    )
    change_signals = tuple(
        _build(
            "change_signals", ChangeSignal, item,
            tuple_fields=("related_entity_ids", "source_evidence_ids"),
            datetime_fields=("observed_at",),
        )
        for item in data.get("change_signals", [])
    )
    response_actions = tuple(
        _build(
            "response_actions", ResponseAction, item,
            enum_fields={"horizon": TimeHorizon},
            tuple_fields=("related_entity_ids",),
        )
        for item in data.get("response_actions", [])
    )
    future_scenarios = tuple(
        _build(
            "future_scenarios", FutureScenario, item,
            enum_fields={
                "kind": ScenarioKind,
                "horizon": TimeHorizon,
                "uncertainty": UncertaintyType,
            },
            tuple_fields=("related_entity_ids", "action_ids"),
        )
        for item in data.get("future_scenarios", [])
    )
    historical_events = tuple(
        _build(
            "historical_events", HistoricalEvent, item,
            enum_fields={"uncertainty": UncertaintyType},
            tuple_fields=("source_references", "known_signal_ids", "affected_entity_ids"),
            datetime_fields=("occurred_at",),
        )
        for item in data.get("historical_events", [])
    )
    bisociations = tuple(
        _build(
            "bisociations", Bisociation, item,
            enum_fields={"approval_status": ApprovalStatus},
            tuple_fields=("related_entity_ids",),
        )
        for item in data.get("bisociations", [])
    )
    risk_assessments = tuple(
        _build(
            "risk_assessments", RiskAssessment, item,
            enum_fields={"status": RiskStatus},
            tuple_fields=("related_entity_ids", "affected_groups", "evidence_references"),
        )
        for item in data.get("risk_assessments", [])
    )
    external_updates = tuple(
        _build(
            "external_updates", ExternalUpdate, item,
            tuple_fields=("affected_entity_ids",),
            datetime_fields=("recorded_at",),
        )
        for item in data.get("external_updates", [])
    )

    try:
        return ProjectModelState(
            project_id=project["project_id"],
            state_id=project["state_id"],
            version=project.get("version", 1),
            parent_state_id=project.get("parent_state_id"),
            assumptions=assumptions,
            variables=variables,
            dependencies=dependencies,
            consequences=consequences,
            risk_assessments=risk_assessments,
            external_updates=external_updates,
            evidence_sources=evidence_sources,
            change_signals=change_signals,
            response_actions=response_actions,
            future_scenarios=future_scenarios,
            historical_events=historical_events,
            bisociations=bisociations,
        )
    except (TypeError, ValueError) as error:
        raise ProjectLoadError(f"{path}: {error}") from error


def load_fria_from_toml(path: str | Path) -> tuple[ProjectModelState, FriaRecord]:
    """Loads a reviewed project and its [fria] table, checking every reference."""
    project = load_project_from_toml(path)
    path = Path(path)
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    fria = data.get("fria")
    if not isinstance(fria, dict):
        raise ProjectLoadError(f"{path}: a [fria] table is required for this command.")
    unknown = set(fria) - {"system_name", "deployer", "intended_purpose", "assessed_on", "elements"}
    if unknown:
        raise ProjectLoadError(f"{path}: unknown [fria] fields: {', '.join(sorted(unknown))}.")
    entries = fria.get("elements", [])
    if not isinstance(entries, list) or not all(isinstance(item, dict) for item in entries):
        raise ProjectLoadError(f"{path}: [[fria.elements]] must be an array of tables.")
    assessed_on = fria.get("assessed_on")
    if isinstance(assessed_on, datetime):
        assessed_on = assessed_on.date()
    try:
        record = FriaRecord(
            system_name=str(fria.get("system_name", "")),
            deployer=str(fria.get("deployer", "")),
            intended_purpose=str(fria.get("intended_purpose", "")),
            assessed_on=assessed_on,
            elements=tuple(
                FriaElement(
                    element=str(item.get("element", "")),
                    statement=str(item.get("statement", "")),
                    based_on=_as_tuple(item.get("based_on"), field_name="fria.elements.based_on"),
                )
                for item in entries
            ),
        )
        validate_fria_references(project, record)
    except (TypeError, ValueError) as error:
        raise ProjectLoadError(f"{path}: {error}") from error
    return project, record


def _toml_safe(value: Any) -> Any:
    """Recursively converts dataclasses/enums into plain TOML-serializable
    values. Leaves None in place — `_strip_none` removes it afterwards — so
    this function stays a pure structural conversion.
    """
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _toml_safe(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, (tuple, list)):
        return [_toml_safe(item) for item in value]
    return value


def _strip_none(value: Any) -> Any:
    """TOML has no null; drop keys whose value is None instead of writing
    one, at every nesting level (e.g. FutureScenario.trigger when unset)."""
    if isinstance(value, dict):
        return {key: _strip_none(item) for key, item in value.items() if item is not None}
    if isinstance(value, list):
        return [_strip_none(item) for item in value]
    return value


def project_to_toml_dict(project: ProjectModelState) -> dict[str, Any]:
    """The write-side mirror of `load_project_from_toml`'s section mapping."""
    result: dict[str, Any] = {
        "project": _strip_none(
            {
                "project_id": project.project_id,
                "state_id": project.state_id,
                "version": project.version,
                "parent_state_id": project.parent_state_id,
                "review_status": "approved",
            }
        )
    }
    sections = {
        "assumptions": project.assumptions,
        "variables": project.variables,
        "consequences": project.consequences,
        "dependencies": project.dependencies,
        "evidence_sources": project.evidence_sources,
        "change_signals": project.change_signals,
        "response_actions": project.response_actions,
        "future_scenarios": project.future_scenarios,
        "historical_events": project.historical_events,
        "bisociations": project.bisociations,
        "risk_assessments": project.risk_assessments,
        "external_updates": project.external_updates,
    }
    for name, items in sections.items():
        if items:
            if name == "variables":
                result[name] = [
                    {"id": item.id, "name": item.name, "value_is_none": True}
                    if isinstance(item, Variable) and item.value is None
                    else _strip_none(_toml_safe(item))
                    for item in items
                ]
            else:
                result[name] = [_strip_none(_toml_safe(item)) for item in items]
    return result


def write_project_toml(project: ProjectModelState, path: str | Path) -> Path:
    """Writes `project` as TOML that `load_project_from_toml` can read back.

    Used after `operations.record_external_update` produces a new,
    version-bumped ProjectModelState, so the result of a reviewed update can
    be saved as the next project file rather than only living in memory.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as handle:
        handle.write(tomli_w.dumps(project_to_toml_dict(project)))
    return target


def draft_proposal_to_toml_text(
    draft: Mapping[str, Any], *, project_id: str, state_id: str
) -> str:
    """Converts a `harness.propose_project_draft` result into TOML project
    text, with a header that marks it as an unreviewed AI draft.

    Deliberately keeps only the fields the draft prompt asks for (id/
    statement, id/name/value, id/source_id/target_id/rationale, id/
    description) — scoring-relevant fields like claim_basis, uncertainty and
    severity are left at their dataclass defaults for a human to set
    deliberately during review, rather than having the model guess them.
    """
    body = tomli_w.dumps(
        {
            "project": {
                "project_id": project_id,
                "state_id": state_id,
                "version": 1,
                "review_status": "draft",
            },
            "assumptions": [
                {"id": item["id"], "statement": item["statement"]}
                for item in draft.get("assumptions", [])
            ],
            "variables": [
                {"id": item["id"], "name": item["name"], "value": item["value"]}
                for item in draft.get("variables", [])
            ],
            "consequences": [
                {"id": item["id"], "description": item["description"]}
                for item in draft.get("consequences", [])
            ],
            "dependencies": [
                {
                    "id": item["id"],
                    "source_id": item["source_id"],
                    "target_id": item["target_id"],
                    "rationale": item["rationale"],
                }
                for item in draft.get("dependencies", [])
            ],
        }
    )
    header_lines = [
        "# AI-GENERATED DRAFT -- requires human review before use.",
        "# Nothing below has been verified. Check every id, statement and",
        "# rationale; correct or delete anything wrong. Scoring fields",
        "# (claim_basis, uncertainty, severity) were deliberately left at",
        "# their defaults for you to set, not guessed by the model.",
        "# Only run `scenario validate`/`scenario report` after reviewing.",
        "#",
    ]
    header_lines.extend(f"# Model's summary: {line}" for line in str(draft.get("summary", "<none>")).splitlines())
    open_questions = draft.get("open_questions") or []
    if open_questions:
        header_lines.append("#")
        header_lines.append("# Open questions the model could not answer from the source material:")
        for question in open_questions:
            header_lines.extend(f"#   - {line}" for line in str(question).splitlines())
    return "\n".join(header_lines) + "\n\n" + body


PROJECT_TEMPLATE = '''\
# Scenario project definition.
# Run `scenario validate this-file.toml` after editing.
# Every [[table]] below is optional except [project] and at least one
# assumption/variable with a dependency between them.

[project]
project_id = "change-me"
state_id = "change-me-v1"
version = 1
review_status = "draft"  # review every statement; change to "approved" only after human review
# parent_state_id = "previous-state-id"  # set when this is an update, not a first draft

[[assumptions]]
id = "example_assumption"
statement = "Describe something you are assuming to be true."
# status = "active"  # active | challenged | invalidated | replaced

[[variables]]
id = "example_variable"
name = "A short label"
value = "some value"

[[dependencies]]
id = "example_dependency"
source_id = "example_assumption"
target_id = "example_variable"
rationale = "Why you believe this dependency exists."
# claim_basis = "hypothetical"  # evidence_supported | model_derived | expert_assessed | hypothetical
# uncertainty = "model"          # epistemic | aleatory | model | scenario
# severity = 0.5                  # 0-1: how bad the outcome is if this holds, independent of confidence
# evidence_references = ["https://..."]
'''


def write_project_template(path: str | Path) -> Path:
    """Writes a commented, minimal-but-valid project template to `path`."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as handle:
        handle.write(PROJECT_TEMPLATE)
    return target
