<p align="center">
  <img src="docs/assets/scenario-hero.svg" alt="Scenario — explore what could change" width="100%">
</p>

<p align="center">
  <strong>Prepare for what could happen. Trace what changes. Reassess as you learn.</strong>
</p>

<p align="center">
  An experimental scenario engine for helping teams explore how changed assumptions
  and new information affect project risks, people and possible outcomes.
</p>

---

## What if success creates consequences no one planned for?

Most project reviews ask whether a plan is likely to succeed. Scenario explores what
else could happen: which dependencies might be affected, what consequences could
emerge, and which parts of an analysis still hold.

The central idea is a **structured analytical model**, not a chat transcript. Each
scenario branch can preserve its starting point, record a counterfactual change, trace
the dependency path and be compared with the baseline.

```mermaid
flowchart LR
    P[Project model] --> B[Baseline scenario]
    B --> C[Counterfactual change]
    C --> T[Trace affected dependencies]
    T --> A[Alternative branch]
    B --> X[Compare]
    A --> X
    X --> R[Replay the change history]
```

## Core prototype

The first Python prototype demonstrates:

- Immutable project-model and scenario state objects.
- Branch-local changes to assumptions and variables.
- Dependency impact tracing with rationale and uncertainty metadata.
- Baseline-versus-branch comparison.
- Replay of recorded operations to reproduce a state.
- Recording a sourced external update and flagging connected risk assessments for review.
- Versioned risk reviews that preserve mitigation and residual-risk decisions.
- SQLite persistence with exact round-trip preservation of state, enums, timestamps,
  operation history and external updates.
- Evidence assessments with explicit source type, relevance, reliability,
  methodological quality and conflicting findings.
- IF/WHEN scenarios with observable triggers, horizons and response actions.
- Historical-event transfer assessments and human-reviewed bisociation candidates.
- Self-contained HTML decision briefs with impact paths, scenario priorities,
  evidence status, historical perspective and a proposed way forward.

The analytical core is deliberately deterministic and reviewable. Numerical outputs
rank questions and paths; they are not probabilities. Impact tracing identifies
connected elements and does not prove that the claimed relationships are causal. The
current prototype has no web/API interface and does not call an AI model.

## Try it locally

Requires Python 3.11 or newer. Install the package before running the test suite:

```sh
python3 -m pip install -e .
python3 -m unittest discover -s backend/tests -v
```

Run the local report-chat harness against a JSON context:

```sh
scenario ask report-context.json "What should the team decide next?" \
  --provider ollama --model qwen3
```

The default Ollama endpoint is `http://127.0.0.1:11434/v1`. A remote
OpenAI-compatible endpoint can be selected with `--provider api --base-url URL`;
its credential must be provided through `SCENARIO_API_KEY` or `--api-key-env`.
Models can only propose structured operations. Scenario remains responsible for
validation, persistence and human approval.

## Project map

```text
backend/src/scenario_core/  Domain models, analysis, persistence and HTML reports
backend/tests/              Unit, regression and end-to-end acceptance tests
docs/market-validation.md   Interview guide and market-research framework
```

## Where the project is

**Stage:** concept and Core prototype. The initial customer segment and market need are
still hypotheses. The current example explores the consequences of changing a
human-oversight assumption in an AI-supported decision system.

The next product gate is customer discovery: understand how a specific group handles
scenario analysis today, what alternatives they use and whether a traceable,
branch-based workflow solves a consequential problem.

Scenario grows out of a broader research question: **what can go wrong when AI works
exactly as intended?** Explore related work on
[mechanism-based foresight](https://github.com/wikstrom-bjorn/mechanism-based-foresight)
and [sociotechnical futures](https://github.com/wikstrom-bjorn/sociotechnical-futures).

## Read more

- [Project vision and principles](docs/project-description.md)
- [Technical architecture and staged MVP plan](docs/technical-architecture.md)
- [Market validation and interview guide](docs/market-validation.md)
- [Swedish interview questionnaire](docs/interview-questionnaire-sv.md)
- [English interview questionnaire](docs/interview-questionnaire-en.md)

## Get involved

Scenario is early-stage and its target market is not yet validated. The most useful
contribution right now is evidence from real work:

- Share a recent scenario-analysis workflow or a problem with the tools you use today.
- Suggest a research, pilot or domain-expert collaboration.
- Report a reproducible issue or contribute a focused improvement.
- If you are interested in funding or sponsorship, start a discussion; no funding
  programme or payment channel is configured yet.

Use the [public research discussion](https://github.com/wikstrom-bjorn/scenario/discussions/1)
for general, non-sensitive input. Use [GitHub Discussions](https://github.com/wikstrom-bjorn/scenario/discussions)
for other use cases, research, pilot and funding conversations. Replies are public and
require a GitHub account. Do not share confidential or identifying information there. See
[CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Please do not post
confidential project, security or personal information.

To take part in a private 30–45 minute research conversation, email
[Björn](mailto:bjorn@bjornwikstrom.com) with the subject “Scenario research conversation”.
Use email only to arrange the conversation; do not send confidential material.

For other direct inquiries, contact [Björn Wikström](mailto:bjorn@bjornwikstrom.com).

## License

Unless stated otherwise, the project source code and documentation are licensed under
the [Apache License 2.0](LICENSE). The license does not grant rights to the Scenario
name or branding.

---

Scenario is an early-stage project. The prototype is a starting point for testing the
analytical workflow, not a validated prediction system or production-ready decision
tool.
