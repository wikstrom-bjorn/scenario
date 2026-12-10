from __future__ import annotations

import argparse
import json
import webbrowser
from html import escape
from importlib import resources
from pathlib import Path

from .eu_ai_act import EU_AI_ACT_PROMPT, load_eu_ai_act_context
from .fria import assess_fria_currency, fria_report_to_dict, render_fria_report
from .harness import (
    REPORT_SYSTEM_PROMPT,
    ModelRouter,
    TaskRoute,
    validate_report_proposal,
)
from .loader import load_fria_from_toml, load_project_from_toml, write_project_template
from .models import AssumptionStatus
from .operations import (
    build_decision_brief,
    challenge_assumption,
    compare_scenarios,
    create_baseline_scenario,
)
from .providers import MockProvider, ModelRequest
from .reporting import render_decision_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="scenario")
    subparsers = parser.add_subparsers(dest="command", required=True)
    init = subparsers.add_parser("init", help="Create an unreviewed project template.")
    init.add_argument("project", type=Path)
    validate = subparsers.add_parser("validate", help="Validate a reviewed project.")
    validate.add_argument("project", type=Path)
    report = subparsers.add_parser("report", help="Write a baseline HTML decision report.")
    report.add_argument("project", type=Path)
    report.add_argument("source_id")
    report.add_argument("--output", type=Path, required=True)
    compare = subparsers.add_parser("compare", help="Compare a challenged assumption with baseline.")
    compare.add_argument("project", type=Path)
    compare.add_argument("assumption_id")
    compare.add_argument("--status", choices=[item.value for item in AssumptionStatus if item is not AssumptionStatus.ACTIVE],
                         default=AssumptionStatus.CHALLENGED.value)
    compare.add_argument("--output", type=Path, required=True)
    ask = subparsers.add_parser("ask", help="Ask a model to explain a serialized Scenario report context.")
    ask.add_argument("context", type=Path)
    ask.add_argument("question")
    ask.add_argument("--provider", default="mock", choices=("mock", "ollama", "api"))
    ask.add_argument("--model", default="qwen3")
    ask.add_argument("--base-url")
    ask.add_argument("--api-key-env", default="SCENARIO_API_KEY")
    ask.add_argument("--eu-ai-act", action="store_true", help="Fetch and apply the European Commission AI Act perspective (requires network).")
    fria = subparsers.add_parser(
        "fria", help="Show which Article 27(1) FRIA elements a model change makes due for review.",
    )
    fria.add_argument("project", type=Path)
    fria.add_argument("--changed", action="append", default=[], metavar="ENTITY_ID",
                      help="Changed assumption, variable or consequence (repeatable).")
    fria.add_argument("--output", type=Path, required=True)
    fria.add_argument("--json", type=Path, help="Also write a machine-readable copy.")
    demo = subparsers.add_parser("demo", help="Write a fictional FRIA demo case and its reports.")
    demo.add_argument("--output-dir", type=Path, default=Path("scenario-demo"))
    demo.add_argument("--open", action="store_true", help="Open the result in a browser.")
    return parser


def _write_new(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(content)
    return path


def run_demo(output_dir: Path) -> Path:
    """Writes the fictional Ekbacka case, a baseline brief and FRIA checks."""
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError(f"{output_dir} is not empty; choose a fresh --output-dir.")
    source = resources.files("scenario_core") / "demo" / "ekbacka_fria.toml"
    project_path = _write_new(output_dir / "ekbacka_fria.toml", source.read_text(encoding="utf-8"))
    project, record = load_fria_from_toml(project_path)
    changed = "a_review_capacity"
    _write_new(output_dir / "decision-brief.html",
               render_decision_report(project, build_decision_brief(project, changed),
                                      title="Ekbacka (fictional): what depends on review capacity"))
    _write_new(output_dir / "fria-baseline.html",
               render_fria_report(project, assess_fria_currency(project, record)))
    after = assess_fria_currency(project, record, (changed,))
    _write_new(output_dir / "fria-after-change.json",
               json.dumps(fria_report_to_dict(after), indent=2, ensure_ascii=False))
    return _write_new(output_dir / "fria-after-change.html", render_fria_report(project, after))


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "init":
            write_project_template(args.project)
            print(args.project)
        elif args.command == "demo":
            result = run_demo(args.output_dir)
            print(f"Fictional demo written to {args.output_dir}/")
            print("  ekbacka_fria.toml        the model and its Article 27(1) links")
            print("  decision-brief.html      what depends on case officer review capacity")
            print("  fria-baseline.html       FRIA elements linked to the model")
            print("  fria-after-change.html   what to revisit if review capacity no longer holds")
            if args.open:
                webbrowser.open(result.resolve().as_uri())
        elif args.command == "fria":
            if args.output.resolve() == args.project.resolve():
                raise ValueError("FRIA output cannot overwrite the project definition.")
            project, record = load_fria_from_toml(args.project)
            report = assess_fria_currency(project, record, args.changed)
            _write_new(args.output, render_fria_report(project, report))
            if args.json:
                _write_new(args.json, json.dumps(fria_report_to_dict(report), indent=2, ensure_ascii=False))
            print(f"{args.output}: {len(report.review_required)} element(s) to review"
                  f"{', ' + str(len(report.missing)) + ' missing' if report.missing else ''}")
        elif args.command in ("validate", "report", "compare"):
            project = load_project_from_toml(args.project)
            if args.command == "validate":
                print(f"Valid reviewed project: {project.project_id} ({project.state_id})")
            elif args.command == "report":
                if args.output.resolve() == args.project.resolve():
                    raise ValueError("Report output cannot overwrite the project definition.")
                html = render_decision_report(project, build_decision_brief(project, args.source_id))
                args.output.parent.mkdir(parents=True, exist_ok=True)
                with args.output.open("x", encoding="utf-8") as handle:
                    handle.write(html)
                print(args.output)
            else:
                if args.output.resolve() == args.project.resolve():
                    raise ValueError("Comparison output cannot overwrite the project definition.")
                baseline = create_baseline_scenario(project, scenario_id="baseline", state_id="baseline-v1")
                result = challenge_assumption(
                    baseline, project, operation_id="reviewed-assumption-change",
                    new_scenario_id="alternative", new_state_id="alternative-v1",
                    assumption_id=args.assumption_id, status=AssumptionStatus(args.status),
                )
                comparison = compare_scenarios(baseline, result.state, project)
                paths = "".join(
                    f"<li>{escape(' → '.join(path.node_path))}</li>"
                    for path in result.impact.paths
                ) or "<li>No downstream dependency recorded.</li>"
                changes = "".join(
                    f"<li>{escape(change.assumption_id)}: {escape(change.baseline_status.value)} "
                    f"→ {escape(change.alternative_status.value)}</li>"
                    for change in comparison.changed_assumptions
                )
                base_html = render_decision_report(
                    project, build_decision_brief(project, args.assumption_id),
                    title="Baseline and counterfactual review",
                )
                section = (
                    "<section><h2>Reviewed counterfactual comparison</h2>"
                    f"<p>Baseline versus alternative:</p><ul>{changes}</ul>"
                    "<h3>Structurally reachable effects</h3><ul>" + paths + "</ul>"
                    "<p>These are potential dependency paths, not a recalculated forecast "
                    "or proof that the consequences will occur. Baseline scores in the "
                    "report below are not a recalculated alternative score.</p></section>"
                )
                args.output.parent.mkdir(parents=True, exist_ok=True)
                with args.output.open("x", encoding="utf-8") as handle:
                    handle.write(base_html.replace("<main>", "<main>" + section, 1))
                print(args.output)
        else:
            context = json.loads(args.context.read_text(encoding="utf-8"))
            if args.provider == "mock":
                provider = MockProvider()
            else:
                route = TaskRoute(
                    provider="ollama" if args.provider == "ollama" else "openai-compatible",
                    model=args.model, base_url=args.base_url, api_key_env=args.api_key_env,
                )
                provider = ModelRouter({"report_chat": route}).provider_for("report_chat")
            source = load_eu_ai_act_context() if args.eu_ai_act else None
            if source is not None:
                context["eu_ai_act_source"] = source
            proposal = validate_report_proposal(provider.generate(ModelRequest(
                task="report_chat", system_prompt=REPORT_SYSTEM_PROMPT + (EU_AI_ACT_PROMPT if source else ""),
                question=args.question, context=context,
            )))
            result = dict(proposal.structured)
            if source is not None:
                result["source_context"] = {key: source[key] for key in ("url", "retrieved_at", "sha256")}
            print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, TypeError) as error:
        parser.exit(2, f"scenario: {error}\n")


if __name__ == "__main__":
    main()
