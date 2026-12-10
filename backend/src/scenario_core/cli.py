from __future__ import annotations

import argparse
import json
from html import escape
from pathlib import Path

from .eu_ai_act import EU_AI_ACT_PROMPT, load_eu_ai_act_context
from .harness import (
    REPORT_SYSTEM_PROMPT,
    ModelRouter,
    ScenarioHarness,
    TaskRoute,
    validate_report_proposal,
)
from .loader import load_project_from_toml, write_project_template
from .models import AssumptionStatus
from .operations import (
    build_decision_brief,
    challenge_assumption,
    compare_scenarios,
    create_baseline_scenario,
)
from .providers import MockProvider, ModelRequest, ProviderError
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
    workbench_context = subparsers.add_parser("workbench-context", help="Write a validated project brief as JSON for the local workbench.")
    workbench_context.add_argument("project", type=Path)
    workbench_context.add_argument("source_id")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "init":
            write_project_template(args.project)
            print(args.project)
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
        elif args.command == "workbench-context":
            project = load_project_from_toml(args.project)
            brief = ScenarioHarness.brief(project, args.source_id)
            provider = MockProvider()
            ScenarioHarness().ask_report(project, brief, "Prepare a report context.", provider=provider)
            print(json.dumps(provider.requests[0].context, ensure_ascii=False))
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
    except (OSError, ValueError, TypeError, ProviderError) as error:
        parser.exit(2, f"scenario: {error}\n")


if __name__ == "__main__":
    main()
