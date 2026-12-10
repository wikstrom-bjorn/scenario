"""Keeps a fundamental rights impact assessment (FRIA) traceable to the model.

Article 27(1) of Regulation (EU) 2024/1689 (the AI Act) lists six elements a
deployer's FRIA must contain, and Article 27(2) requires the deployer to update
the assessment when any of those elements has changed or is no longer up to
date. This module links each element to the model entities it rests on. When
an assumption or variable changes, it reports which elements need human review
and why, using the same deterministic dependency tracing as the rest of the
core.

What this is not: a legal assessment, a classification of whether a system is
high-risk, or a filled-in copy of the Commission's official template. The
element titles below paraphrase Article 27(1); consult the regulation and the
AI Office template for the authoritative wording.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from html import escape
from typing import Any

from .models import ProjectModelState
from .operations import trace_impacts

ARTICLE_27_ELEMENTS: dict[str, str] = {
    "a": "Deployer processes in which the system is used, in line with its intended purpose",
    "b": "Period of time and frequency of intended use",
    "c": "Categories of natural persons and groups likely to be affected",
    "d": "Specific risks of harm to those persons or groups",
    "e": "Implementation of human oversight measures",
    "f": "Measures if the risks materialise, including internal governance and complaint mechanisms",
}

ELEMENT_STATUSES = ("current", "review_required", "missing")


@dataclass(frozen=True, slots=True)
class FriaElement:
    element: str
    statement: str
    based_on: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.element not in ARTICLE_27_ELEMENTS:
            raise ValueError(
                f"FRIA element {self.element!r} must be one of "
                f"{', '.join(ARTICLE_27_ELEMENTS)} (Article 27(1) points a-f)."
            )
        if not self.statement.strip():
            raise ValueError(f"FRIA element {self.element!r} requires a statement.")
        if not isinstance(self.based_on, tuple) or not self.based_on:
            raise ValueError(
                f"FRIA element {self.element!r} must name the model entities it is based on."
            )
        if len(self.based_on) != len(set(self.based_on)):
            raise ValueError(f"FRIA element {self.element!r} lists an entity twice.")


@dataclass(frozen=True, slots=True)
class FriaRecord:
    system_name: str
    deployer: str
    intended_purpose: str
    assessed_on: date
    elements: tuple[FriaElement, ...]

    def __post_init__(self) -> None:
        for name in ("system_name", "deployer", "intended_purpose"):
            if not getattr(self, name).strip():
                raise ValueError(f"[fria] {name} is required.")
        if not isinstance(self.assessed_on, date):
            raise TypeError("[fria] assessed_on must be a date.")
        letters = [item.element for item in self.elements]
        if len(letters) != len(set(letters)):
            raise ValueError("Each Article 27(1) element may appear only once.")


@dataclass(frozen=True, slots=True)
class ReviewReason:
    changed_id: str
    entity_id: str
    path: tuple[str, ...]
    explanation: str


@dataclass(frozen=True, slots=True)
class FriaElementStatus:
    element: str
    title: str
    status: str
    statement: str | None
    based_on: tuple[str, ...]
    reasons: tuple[ReviewReason, ...]


@dataclass(frozen=True, slots=True)
class FriaCurrencyReport:
    record: FriaRecord
    changed_ids: tuple[str, ...]
    elements: tuple[FriaElementStatus, ...]

    @property
    def review_required(self) -> tuple[str, ...]:
        return tuple(item.element for item in self.elements if item.status == "review_required")

    @property
    def missing(self) -> tuple[str, ...]:
        return tuple(item.element for item in self.elements if item.status == "missing")

    @property
    def template_items(self) -> tuple[TemplateItemStatus, ...]:
        return assess_template_items(self)


# The European Commission's draft FRIA template (published for consultation on
# 16 November 2026). Each item lists the Article 27(1) elements it answers.
# Section 7 and the public summary for the EU database are derived from the
# other sections, so they go stale with them. The draft may change before adoption.
TEMPLATE_VERSION = "Draft FRIA template, European Commission, 16 November 2026"
TEMPLATE_ITEMS: tuple[tuple[str, str, tuple[str, ...], bool], ...] = (
    ("2.1", "Intended purpose and processes", ("a",), False),
    ("2.2", "Period of time and frequency of use", ("b",), False),
    ("3", "Likely affected categories of persons or groups", ("c",), False),
    ("4", "Fundamental rights impact and risks of harm (4.1, 4.2)", ("d",), False),
    ("5.1", "Human oversight measures implemented", ("e",), False),
    ("5.2", "Competence, training, authority and support of overseers", ("e",), False),
    ("6.1", "Monitoring, reporting, evaluation and response", ("f",), False),
    ("6.2", "Complaints, internal governance and redress", ("f",), False),
    ("7.1", "Overall conclusion (synthesis of Section 4)", ("d",), True),
    ("S.1", "Public summary: about the AI system", ("a", "b"), True),
    ("S.2", "Public summary: likely affected persons or groups", ("c",), True),
    ("S.3", "Public summary: rights impact and risks of harm", ("d",), True),
    ("S.4", "Public summary: human oversight", ("e",), True),
    ("S.5", "Public summary: measures if risks materialise", ("f",), True),
    ("S.6", "Public summary: overall conclusion", ("d",), True),
)


@dataclass(frozen=True, slots=True)
class TemplateItemStatus:
    item: str
    title: str
    elements: tuple[str, ...]
    derived: bool
    status: str


def assess_template_items(report: FriaCurrencyReport) -> tuple[TemplateItemStatus, ...]:
    """Maps element statuses onto the draft template's questions.

    Granularity is the Article 27(1) element: every question answering a
    flagged element is flagged. A finer mapping needs per-question links.
    """
    by_letter = {item.element: item.status for item in report.elements}
    result = []
    for item, title, letters, derived in TEMPLATE_ITEMS:
        statuses = {by_letter.get(letter, "missing") for letter in letters}
        status = (
            "review_required" if "review_required" in statuses
            else "missing" if "missing" in statuses else "current"
        )
        result.append(TemplateItemStatus(item, title, letters, derived, status))
    return tuple(result)


def _entity_index(project: ProjectModelState) -> dict[str, tuple[str, ...]]:
    """Maps every referenceable entity ID to the graph nodes it is attached to."""
    index: dict[str, tuple[str, ...]] = {}
    for node in (*project.assumptions, *project.variables, *project.consequences):
        index[node.id] = (node.id,)
    for risk in project.risk_assessments:
        index[risk.id] = risk.related_entity_ids
    for action in project.response_actions:
        index[action.id] = action.related_entity_ids
    for scenario in project.future_scenarios:
        index[scenario.id] = scenario.related_entity_ids
    for signal in project.change_signals:
        index[signal.id] = signal.related_entity_ids
    return index


def validate_fria_references(project: ProjectModelState, record: FriaRecord) -> None:
    known = _entity_index(project)
    for item in record.elements:
        unknown = [entity for entity in item.based_on if entity not in known]
        if unknown:
            raise ValueError(
                f"FRIA element {item.element!r} references unknown entities: {', '.join(unknown)}."
            )


def assess_fria_currency(
    project: ProjectModelState,
    record: FriaRecord,
    changed_ids: Iterable[str] = (),
) -> FriaCurrencyReport:
    """Reports which Article 27(1) elements a set of model changes touches.

    An element needs review when an entity it is based on is a changed node, is
    structurally reachable from one, or (for risks, actions, scenarios and
    signals) is attached to such a node. Reachability is a prompt for human
    review, not proof that the element is wrong.
    """
    validate_fria_references(project, record)
    changed = tuple(dict.fromkeys(changed_ids))
    node_ids = {node.id for node in (*project.assumptions, *project.variables, *project.consequences)}
    for changed_id in changed:
        if changed_id not in node_ids:
            raise ValueError(
                f"Changed entity {changed_id!r} must be an assumption, variable or consequence."
            )

    reached: dict[str, list[tuple[str, tuple[str, ...], str]]] = {}
    for changed_id in changed:
        reached.setdefault(changed_id, []).append(
            (changed_id, (changed_id,), "This entity was changed directly.")
        )
        for path in trace_impacts(project, changed_id).paths:
            reached.setdefault(path.target_id, []).append(
                (changed_id, path.node_path, " → ".join(path.explanations))
            )

    index = _entity_index(project)
    by_letter = {item.element: item for item in record.elements}
    statuses: list[FriaElementStatus] = []
    for letter, title in ARTICLE_27_ELEMENTS.items():
        item = by_letter.get(letter)
        if item is None:
            statuses.append(FriaElementStatus(letter, title, "missing", None, (), ()))
            continue
        reasons: list[ReviewReason] = []
        for entity_id in item.based_on:
            for node_id in index[entity_id]:
                for changed_id, path, explanation in reached.get(node_id, ()):
                    via = "" if node_id == entity_id else f" ({entity_id} is attached to {node_id})"
                    reasons.append(ReviewReason(changed_id, entity_id, path, explanation + via))
        unique = tuple(dict.fromkeys(reasons))
        statuses.append(
            FriaElementStatus(
                letter, title, "review_required" if unique else "current",
                item.statement, item.based_on, unique,
            )
        )
    return FriaCurrencyReport(record=record, changed_ids=changed, elements=tuple(statuses))


def fria_report_to_dict(report: FriaCurrencyReport) -> dict[str, Any]:
    record = report.record
    return {
        "legal_basis": "Regulation (EU) 2024/1689, Article 27(1) points a-f (titles paraphrased)",
        "disclaimer": "Structural review prompts, not a legal assessment or compliance certification.",
        "system_name": record.system_name,
        "deployer": record.deployer,
        "intended_purpose": record.intended_purpose,
        "assessed_on": record.assessed_on.isoformat(),
        "changed_ids": list(report.changed_ids),
        "elements": [
            {
                "element": item.element,
                "title": item.title,
                "status": item.status,
                "statement": item.statement,
                "based_on": list(item.based_on),
                "reasons": [
                    {
                        "changed_id": reason.changed_id,
                        "entity_id": reason.entity_id,
                        "path": list(reason.path),
                        "explanation": reason.explanation,
                    }
                    for reason in item.reasons
                ],
            }
            for item in report.elements
        ],
        "template": {
            "version": TEMPLATE_VERSION,
            "items": [
                {
                    "item": item.item,
                    "title": item.title,
                    "elements": list(item.elements),
                    "derived": item.derived,
                    "status": item.status,
                }
                for item in report.template_items
            ],
        },
    }


_STATUS_LABEL = {
    "current": "Current",
    "review_required": "Review required",
    "missing": "Missing",
}


def render_fria_report(project: ProjectModelState, report: FriaCurrencyReport) -> str:
    def text(value: object) -> str:
        return escape(str(value), quote=True)

    record = report.record
    labels: dict[str, str] = {}
    for node in (*project.assumptions, *project.variables, *project.consequences):
        labels[node.id] = getattr(node, "statement", None) or getattr(node, "name", None) or node.description

    if report.changed_ids:
        changed = "".join(
            f"<li><code>{text(item)}</code> — {text(labels.get(item, item))}</li>"
            for item in report.changed_ids
        )
        summary = (
            f"<p class=\"lead\"><b>{len(report.review_required)} of 6</b> Article 27(1) elements "
            f"need human review after this change"
            f"{'' if not report.missing else f', and {len(report.missing)} are missing'}.</p>"
            f"<p>Changed in the model:</p><ul>{changed}</ul>"
        )
    else:
        summary = (
            "<p class=\"lead\">Baseline: no change applied. "
            f"{6 - len(report.missing)} of 6 elements are linked to the model"
            f"{'' if not report.missing else f'; {len(report.missing)} missing'}.</p>"
        )

    cards = []
    for item in report.elements:
        if item.status == "missing":
            body = "<p class=\"muted\">Not recorded. Article 27(1) expects this element.</p>"
        else:
            reasons = "".join(
                f"<li><b>{text(reason.changed_id)}</b> was changed directly.</li>"
                if len(reason.path) == 1 and reason.entity_id == reason.changed_id else
                f"<li><b>{text(reason.changed_id)}</b> reaches <b>{text(reason.entity_id)}</b>: "
                f"<span class=\"path\">{text(' → '.join(reason.path))}</span>"
                f"<br><span class=\"muted\">{text(reason.explanation)}</span></li>"
                for reason in item.reasons
            )
            body = (
                f"<p>{text(item.statement)}</p>"
                f"<p class=\"muted\">Based on: {text(', '.join(item.based_on))}</p>"
                + (f"<h4>Why review</h4><ul>{reasons}</ul>" if reasons else "")
            )
        cards.append(
            f"<article class=\"element {item.status}\">"
            f"<div class=\"head\"><span class=\"letter\">27(1)({item.element})</span>"
            f"<strong>{text(item.title)}</strong>"
            f"<span class=\"badge\">{_STATUS_LABEL[item.status]}</span></div>{body}</article>"
        )

    derived_tag = ' <span class="muted">(derived)</span>'
    template_rows = "".join(
        f"<tr class=\"{item.status}\"><td><code>{text(item.item)}</code></td>"
        f"<td>{text(item.title)}{derived_tag if item.derived else ''}</td>"
        f"<td>{text(', '.join(item.elements))}</td>"
        f"<td><span class=\"badge\">{_STATUS_LABEL[item.status]}</span></td></tr>"
        for item in report.template_items
    )
    flagged = sum(1 for item in report.template_items if item.status == "review_required")
    template_section = (
        f"<h2>In the Commission's draft template</h2>"
        f"<p><b>{flagged} of {len(report.template_items)}</b> questions in the draft template, "
        f"including derived sections and the public summary for the EU database, rest on "
        f"elements flagged above.</p>"
        f"<div class=\"scroll\"><table><thead><tr><th>Question</th><th>Topic</th>"
        f"<th>Art. 27(1)</th><th>Status</th></tr></thead><tbody>{template_rows}</tbody></table></div>"
        f"<p class=\"muted\">Mapped against the {text(TEMPLATE_VERSION)}, which may change before "
        f"adoption. The mapping is at element level: every question answering a flagged element "
        f"is flagged. Questions marked derived summarise other sections.</p>"
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>FRIA currency check: {text(record.system_name)}</title>
  <style>
    :root {{ color-scheme: light; --ink:#18221e; --muted:#607068; --paper:#f5f2ea;
      --panel:#fffdf8; --accent:#176b55; --line:#ccd4cf; --warn:#9c5b19; --bad:#9b2c2c; }}
    * {{ box-sizing: border-box; }}
    body {{ margin:0; background:var(--paper); color:var(--ink); font:16px/1.55 system-ui,sans-serif; }}
    main {{ max-width:960px; margin:auto; padding:48px 24px 80px; }}
    header {{ border-bottom:4px solid var(--accent); margin-bottom:24px; }}
    h1 {{ font-size:clamp(1.8rem,5vw,3.2rem); line-height:1.05; margin:0 0 12px; }}
    .muted, .meta {{ color:var(--muted); }}
    .lead {{ font-size:1.2rem; }}
    .notice {{ background:#e8f2ed; border:1px solid #a5c7b8; padding:14px 16px; }}
    .element {{ background:var(--panel); border:1px solid var(--line); border-left:6px solid var(--accent);
      padding:16px 18px; margin:14px 0; break-inside:avoid; }}
    .element.review_required {{ border-left-color:var(--warn); }}
    .element.missing {{ border-left-color:var(--bad); }}
    .head {{ display:flex; gap:12px; align-items:baseline; flex-wrap:wrap; }}
    .head strong {{ flex:1; min-width:220px; }}
    .letter {{ font-family:ui-monospace,monospace; color:var(--muted); }}
    .badge {{ font-size:.85rem; font-weight:700; padding:2px 10px; border-radius:99px;
      background:#e8f2ed; color:var(--accent); }}
    .review_required .badge {{ background:#f6ead9; color:var(--warn); }}
    .missing .badge {{ background:#f6dede; color:var(--bad); }}
    .path {{ font-family:ui-monospace,monospace; font-size:.9rem; overflow-wrap:anywhere; }}
    h4 {{ margin:12px 0 4px; }}
    code {{ font-family:ui-monospace,monospace; }}
    h2 {{ margin-top:40px; border-left:5px solid var(--accent); padding-left:12px; }}
    .scroll {{ overflow-x:auto; }}
    table {{ width:100%; border-collapse:collapse; background:var(--panel); }}
    th, td {{ border:1px solid var(--line); padding:8px 10px; text-align:left; vertical-align:top; }}
    th {{ background:#e8f2ed; }}
    tr.review_required .badge {{ background:#f6ead9; color:var(--warn); }}
    tr.missing .badge {{ background:#f6dede; color:var(--bad); }}
  </style>
</head>
<body>
<main>
  <header>
    <h1>FRIA currency check</h1>
    <p class="meta">{text(record.system_name)} · {text(record.deployer)} · assessed
      {text(record.assessed_on.isoformat())} · model {text(project.state_id)}</p>
  </header>
  <p><b>Intended purpose:</b> {text(record.intended_purpose)}</p>
  {summary}
  <div class="notice">Article 27 of the AI Act requires deployers to update a fundamental
    rights impact assessment when any of its elements changes or is no longer up to date.
    This page shows which elements are structurally linked to the changed parts of the
    model. Reachability is a prompt for human review, not proof of harm, and this is not a
    legal assessment or a compliance certification. Element titles paraphrase Article 27(1).</div>
  {''.join(cards)}
  {template_section}
</main>
</body>
</html>
"""
