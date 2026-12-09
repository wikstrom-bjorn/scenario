from __future__ import annotations

import argparse
import json
from pathlib import Path

from .harness import (
    REPORT_SYSTEM_PROMPT,
    ModelRouter,
    TaskRoute,
    validate_report_proposal,
)
from .providers import MockProvider, ModelRequest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="scenario")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ask = subparsers.add_parser(
        "ask",
        help="Ask a model to explain a serialized Scenario report context.",
    )
    ask.add_argument("context", type=Path)
    ask.add_argument("question")
    ask.add_argument("--provider", default="mock", choices=("mock", "ollama", "api"))
    ask.add_argument("--model", default="qwen3")
    ask.add_argument("--base-url")
    ask.add_argument("--api-key-env", default="SCENARIO_API_KEY")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "ask":
        context = json.loads(args.context.read_text(encoding="utf-8"))
        if args.provider == "mock":
            provider = MockProvider()
        else:
            route = TaskRoute(
                provider=(
                    "ollama" if args.provider == "ollama" else "openai-compatible"
                ),
                model=args.model,
                base_url=args.base_url,
                api_key_env=args.api_key_env,
            )
            provider = ModelRouter({"report_chat": route}).provider_for("report_chat")
        # CLI contexts are already decision-brief payloads; keep model interaction
        # provider-only until import/export supports full ProjectModelState values.
        proposal = validate_report_proposal(
            provider.generate(
                ModelRequest(
                    task="report_chat",
                    system_prompt=REPORT_SYSTEM_PROMPT,
                    question=args.question,
                    context=context,
                )
            )
        )
        print(json.dumps(proposal.structured, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
