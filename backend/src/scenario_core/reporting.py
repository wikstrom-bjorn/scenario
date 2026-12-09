from __future__ import annotations

from collections.abc import Iterable
from html import escape
from pathlib import Path

from .models import ProjectModelState
from .operations import DecisionBrief, ScenarioPrioritySensitivity


def _text(value: object) -> str:
    return escape(str(value), quote=True)


def _list(items: Iterable[str], *, empty: str = "None recorded") -> str:
    values = list(items)
    if not values:
        return f"<p class=\"muted\">{_text(empty)}</p>"
    return "<ul>" + "".join(f"<li>{_text(item)}</li>" for item in values) + "</ul>"


def _score(value: float) -> str:
    return f"{value:.2f}"


def _components(items: Iterable[tuple[str, float]]) -> str:
    return "".join(
        f"<li>{_text(name)}: {_score(value)}</li>" for name, value in items
    )


def _node_label(project: ProjectModelState, node_id: str) -> str:
    for node in (
        *project.assumptions,
        *project.variables,
        *project.consequences,
    ):
        if node.id == node_id:
            if hasattr(node, "name"):
                return node.name
            if hasattr(node, "statement"):
                return node.statement
            return node.description
    return node_id


def _path_svg(project: ProjectModelState, brief: DecisionBrief) -> str:
    paths = brief.ranked_paths[:6]
    if not paths:
        return '<p class="muted">No downstream paths recorded.</p>'

    width = 920
    row_height = 92
    height = row_height * len(paths) + 38
    rows = [
        (
            f'<svg class="impact-map" viewBox="0 0 {width} {height}" '
            'role="img" aria-label="Ranked impact paths">'
        )
    ]
    for row, ranked in enumerate(paths):
        y = 28 + row * row_height
        nodes = ranked.path.node_path
        gap = min(210, (width - 40) / max(1, len(nodes) - 1))
        for index, node_id in enumerate(nodes):
            x = 20 + index * gap
            if index:
                previous = 20 + (index - 1) * gap
                rows.append(
                    f'<line x1="{previous + 150}" y1="{y + 22}" '
                    f'x2="{x}" y2="{y + 22}" class="edge"/>'
                )
                rows.append(
                    f'<polygon points="{x - 7},{y + 17} {x},{y + 22} '
                    f'{x - 7},{y + 27}" class="arrow"/>'
                )
            rows.append(
                f'<rect x="{x}" y="{y}" width="150" height="44" rx="8" '
                'class="node"/>'
            )
            label = _node_label(project, node_id)
            truncated = label if len(label) <= 24 else f"{label[:21]}..."
            rows.append(
                f'<text x="{x + 75}" y="{y + 18}" text-anchor="middle" '
                f'class="node-label">{_text(truncated)}</text>'
            )
            rows.append(
                f'<text x="{x + 75}" y="{y + 34}" text-anchor="middle" '
                f'class="node-id">{_text(node_id)}</text>'
            )
        rows.append(
            f'<text x="{width - 30}" y="{y + 57}" text-anchor="end" '
            f'class="score">impact {_score(ranked.impact_index)} '
            f'(confidence {_score(ranked.confidence_index)} '
            f'&times; severity {_score(ranked.severity_index)})</text>'
        )
    rows.append("</svg>")
    return "".join(rows)


def render_decision_report(
    project: ProjectModelState,
    brief: DecisionBrief,
    *,
    title: str = "Scenario decision brief",
    sensitivity: tuple[ScenarioPrioritySensitivity, ...] | None = None,
) -> str:
    scenario_titles = {item.scenario.id: item.scenario.title for item in brief.prioritized_scenarios}
    sensitivity_section = "".join(
        f"""
        <article class="sensitivity">
          <strong>{_text(scenario_titles.get(item.scenario_id, item.scenario_id))}</strong>
          <p><b>Baseline priority:</b> {_score(item.baseline_priority_index)}
             (rank {item.baseline_rank})</p>
          <p><b>Range under weight variation:</b>
             priority {_score(item.priority_index_range[0])}–{_score(item.priority_index_range[1])},
             rank {item.rank_range[0]}–{item.rank_range[1]}</p>
          <p><b>{"Rank is stable across weight variation." if item.rank_is_stable else "Rank changes under weight variation — read this priority as fragile, not settled."}</b></p>
        </article>
        """
        for item in (sensitivity or ())
    )
    scenarios = "".join(
        f"""
        <article class="scenario">
          <div class="scenario-head">
            <span class="tag">{_text(item.scenario.kind.value.upper())}</span>
            <strong>{_text(item.scenario.title)}</strong>
            <span class="index">priority {_score(item.priority_index)}
              (confidence {_score(item.confidence_index)}
              &times; severity {_score(item.severity_index)} feeds in,
              among other factors)</span>
          </div>
          <p><b>Premise:</b> {_text(item.scenario.premise)}</p>
          <p><b>Expected effect:</b> {_text(item.scenario.expected_effect)}</p>
          <p><b>Horizon:</b> {_text(item.scenario.horizon.value.replace("_", " "))}</p>
          <p><b>Trigger:</b> {_text(item.scenario.trigger or "No external trigger defined")}</p>
          <p><b>Action coverage:</b> {"covered" if item.action_coverage else "missing"}</p>
          <p><b>Affected entities:</b> {_text(", ".join(item.affected_entity_ids))}</p>
          <p><b>Connected risks:</b> {_text(", ".join(item.affected_risk_ids) or "None")}</p>
        </article>
        """
        for item in brief.prioritized_scenarios
    ) or '<p class="muted">No future scenarios recorded.</p>'

    actions = "".join(
        f"""
        <article class="action">
          <strong>{_text(action.description)}</strong>
          <dl>
            <dt>Responsible</dt><dd>{_text(action.responsible_role)}</dd>
            <dt>When</dt><dd>{_text(action.trigger)}</dd>
            <dt>Indicator</dt><dd>{_text(action.indicator)}</dd>
            <dt>Horizon</dt><dd>{_text(action.horizon.value.replace("_", " "))}</dd>
          </dl>
        </article>
        """
        for action in project.response_actions
    ) or '<p class="muted">No response actions recorded.</p>'

    evidence = "".join(
        f"""
        <tr>
          <td>{_text(item.entity_id)}</td>
          <td>{_score(item.strength)}</td>
          <td>{_score(item.balance)}</td>
          <td>{len(item.supporting_source_ids)}</td>
          <td>{len(item.contradicting_source_ids)}</td>
          <td>{item.conflicting_source_count}</td>
        </tr>
        """
        for item in brief.evidence_assessments
    ) or '<tr><td colspan="6">No evidence assessments.</td></tr>'

    historical = "".join(
        f"""
        <article class="historical">
          <strong>{_text(item.event.title)}</strong>
          {"" if item.assessed else '<p class="muted"><b>Not yet assessed:</b> no similarity judgment was supplied for this event; the score below uses neutral placeholder values and should not be read as an actual analysis.</p>'}
          <p>{_text(item.event.fact_summary)}</p>
          <p><b>Mechanism:</b> {_text(item.event.mechanism)}</p>
          <p><b>Counterfactual hypothesis:</b> {_text(item.event.counterfactual_hypothesis or "Not stated")}</p>
          <p><b>Transferability:</b> {_score(item.score)} —
             {"review for applicability" if item.transferable else "do not transfer without further evidence"}</p>
          <p><b>Components:</b></p>
          <ul>{_components(item.component_scores)}</ul>
        </article>
        """
        for item in brief.historical_assessments
    ) or '<p class="muted">No historical analogues recorded.</p>'

    bisociations = "".join(
        f"""
        <article class="bisociation">
          <strong>{_text(item.bisociation.title)}</strong>
          <p>{_text(item.bisociation.domain_a)} / {_text(item.bisociation.concept_a)}
             ↔ {_text(item.bisociation.domain_b)} / {_text(item.bisociation.concept_b)}</p>
          <p>{_text(item.bisociation.mechanism)}</p>
          <p><b>Candidate index:</b> {_score(item.score)}.
             {"Ready for human review." if item.ready_for_review else "Insufficient support."}</p>
          <p><b>Components:</b></p>
          <ul>{_components(item.component_scores)}</ul>
        </article>
        """
        for item in brief.bisociation_assessments
    ) or '<p class="muted">No cross-domain hypotheses recorded.</p>'

    paths = "".join(
        f"""
        <article class="path">
          <span class="index">impact {_score(item.impact_index)}
            (confidence {_score(item.confidence_index)}
            &times; severity {_score(item.severity_index)})</span>
          <p><b>{" → ".join(_text(node) for node in item.path.node_path)}</b></p>
          {_list(item.path.explanations, empty="No rationale recorded")}
        </article>
        """
        for item in brief.ranked_paths
    ) or '<p class="muted">No impact paths recorded.</p>'

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{_text(title)}</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #18221e; --muted: #607068; --paper: #f5f2ea;
      --panel: #fffdf8; --accent: #176b55; --line: #ccd4cf;
      --warn: #9c5b19; --blue: #315f85;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: var(--paper); color: var(--ink);
            font: 16px/1.55 system-ui, sans-serif; }}
    main {{ max-width: 1080px; margin: auto; padding: 48px 24px 80px; }}
    header {{ border-bottom: 4px solid var(--accent); margin-bottom: 32px; }}
    h1 {{ font-size: clamp(2rem, 6vw, 4rem); line-height: 1; margin: 0 0 16px; }}
    h2 {{ margin-top: 44px; border-left: 5px solid var(--accent); padding-left: 12px; }}
    .meta, .muted {{ color: var(--muted); }}
    .notice {{ background: #e8f2ed; border: 1px solid #a5c7b8; padding: 16px; }}
    section {{ scroll-margin-top: 20px; }}
    .impact-map {{ width: 100%; height: auto; background: var(--panel);
                   border: 1px solid var(--line); }}
    .edge {{ stroke: #6c7f75; stroke-width: 2; }}
    .arrow {{ fill: #6c7f75; }}
    .node {{ fill: #e8f2ed; stroke: var(--accent); }}
    .node-label {{ fill: var(--ink); font-size: 10px; font-weight: 700; }}
    .node-id {{ fill: var(--muted); font-size: 9px; }}
    .score, .index {{ color: var(--warn); fill: var(--warn); font-weight: 700; }}
    .scenario, .action, .historical, .bisociation, .path, .sensitivity {{
      background: var(--panel); border: 1px solid var(--line);
      padding: 18px; margin: 14px 0; break-inside: avoid;
    }}
    .scenario-head {{ display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
    .scenario-head strong {{ flex: 1; min-width: 240px; }}
    .tag {{ background: var(--accent); color: white; padding: 2px 8px; border-radius: 99px; }}
    dl {{ display: grid; grid-template-columns: 120px 1fr; gap: 5px 12px; margin-bottom: 0; }}
    dt {{ font-weight: 700; }} dd {{ margin: 0; }}
    table {{ width: 100%; border-collapse: collapse; background: var(--panel); }}
    th, td {{ border: 1px solid var(--line); padding: 9px; text-align: left; }}
    th {{ background: #e8f2ed; }}
    @media print {{
      body {{ background: white; }} main {{ max-width: none; padding: 0; }}
      h2 {{ break-after: avoid; }} .impact-map {{ max-height: 260px; }}
    }}
  </style>
</head>
<body>
<main>
  <header>
    <h1>{_text(title)}</h1>
    <p class="meta">Project {_text(project.project_id)} · model {_text(project.state_id)}
      · version {project.version} · source {_text(brief.source_id)}</p>
  </header>
  <div class="notice">
    Impact and candidate scores are transparent ranking aids, not probabilities.
    Causal claims, historical transfer, and bisociations require human review.
    Every impact figure is shown as <b>confidence &times; severity</b>: confidence
    reflects how much to trust the claimed chain of dependencies (it decreases
    with chain length and weaker evidence), while severity reflects how bad the
    outcome would be if the chain holds (it does not decrease with chain
    length). Read both components, not just the combined number — a low
    combined score can mean "unlikely chain" or "uncertain but severe," and
    those call for different responses.
  </div>

  <section>
    <h2>1. Impact map</h2>
    {_path_svg(project, brief)}
  </section>

  <section>
    <h2>2. Ranked impact paths</h2>
    {paths}
  </section>

  <section>
    <h2>3. Evidence status</h2>
    <table>
      <thead><tr><th>Entity</th><th>Strength</th><th>Balance</th>
      <th>Supporting</th><th>Contradicting</th><th>Conflicts</th></tr></thead>
      <tbody>{evidence}</tbody>
    </table>
  </section>

  <section>
    <h2>4. IF / WHEN scenarios</h2>
    {scenarios}
  </section>

  <section>
    <h2>5. Way forward</h2>
    {actions}
  </section>

  <section>
    <h2>6. Historical perspective</h2>
    {historical}
  </section>

  <section>
    <h2>7. Bisociation candidates</h2>
    {bisociations}
  </section>

  <section>
    <h2>8. Priority sensitivity</h2>
    {sensitivity_section or '<p class="muted">No sensitivity assessment supplied. Pass `sensitivity=assess_scenario_priority_sensitivity(...)` to show whether scenario priorities hold under weight variation.</p>'}
  </section>
</main>
</body>
</html>
"""


def write_decision_report(
    output_path: str | Path,
    project: ProjectModelState,
    brief: DecisionBrief,
    *,
    title: str = "Scenario decision brief",
    sensitivity: tuple[ScenarioPrioritySensitivity, ...] | None = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        render_decision_report(project, brief, title=title, sensitivity=sensitivity),
        encoding="utf-8",
    )
    return path
