"""Explore an unapproved public-issue model without producing a reviewed report.

This calls Scenario's deterministic core, not the approval-gated project CLI.
Graph edges are authored hypotheses; reachability is not causality.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from scenario_core.models import (
    Assumption,
    AssumptionStatus,
    ClaimBasis,
    Consequence,
    Dependency,
    ProjectModelState,
    UncertaintyType,
    Variable,
)
from scenario_core.operations import (
    challenge_assumption,
    compare_scenarios,
    create_baseline_scenario,
    trace_impacts,
)


def main() -> None:
    with Path(__file__).with_name("project-draft.toml").open("rb") as handle:
        data = tomllib.load(handle)
    if data["project"]["review_status"] != "draft":
        raise ValueError("This exploratory example requires an unapproved draft.")

    project = ProjectModelState(
        project_id=data["project"]["project_id"],
        state_id=data["project"]["state_id"],
        version=data["project"]["version"],
        assumptions=tuple(Assumption(**item) for item in data["assumptions"]),
        variables=tuple(Variable(**item) for item in data["variables"]),
        consequences=tuple(Consequence(**item) for item in data["consequences"]),
        dependencies=tuple(
            Dependency(
                id=item["id"],
                source_id=item["source_id"],
                target_id=item["target_id"],
                rationale=item["rationale"],
                claim_basis=ClaimBasis(item.get("claim_basis", "hypothetical")),
                uncertainty=UncertaintyType(item.get("uncertainty", "model")),
                evidence_references=tuple(item.get("evidence_references", [])),
            )
            for item in data["dependencies"]
        ),
    )
    baseline = create_baseline_scenario(
        project, scenario_id="baseline", state_id="baseline-v1"
    )
    traces = {}
    for assumption in project.assumptions:
        impact = trace_impacts(project, assumption.id)
        counterfactual = challenge_assumption(
            baseline,
            project,
            operation_id=f"challenge-{assumption.id}",
            new_scenario_id=f"counterfactual-{assumption.id}",
            new_state_id=f"counterfactual-{assumption.id}-v1",
            assumption_id=assumption.id,
            status=AssumptionStatus.CHALLENGED,
        )
        comparison = compare_scenarios(baseline, counterfactual.state, project)
        change = comparison.changed_assumptions[0]
        traces[assumption.id] = {
            "reachable_targets": list(impact.affected_node_ids),
            "paths": [
                {"nodes": list(path.node_path), "dependencies": list(path.dependency_ids)}
                for path in impact.paths
            ],
            "status_change": {
                "from": change.baseline_status.value,
                "to": change.alternative_status.value,
            },
        }

    print(
        json.dumps(
            {
                "issue": "canada-ca/aia-eia-js#1124",
                "source_commit": "b62573389db4946b4d70b7fa62c4ca8d9990dba3",
                "review_status": "draft",
                "warning": "Analyst-authored graph reachability is not causality or a measured outcome.",
                "traces": traces,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
