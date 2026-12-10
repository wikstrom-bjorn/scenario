<p align="center">
  <img src="docs/assets/scenario-hero.svg" alt="Scenario — explore what could change" width="100%">
</p>

<p align="center">
  <strong>Make future consequences visible before they become surprises.</strong>
</p>

<p align="center">
  Scenario is a structured, traceable analysis harness for exploring what a project
  could change for people, organisations and society.
</p>

<p align="center">
  <a href="examples/citizen-triage-report.html">Open the example report</a> ·
  <a href="https://github.com/wikstrom-bjorn/scenario/discussions/1">Join the research discussion</a> ·
  <a href="#run-locally">Run locally</a>
</p>

---

## What Scenario does

Many project reviews ask whether a plan can succeed against its intended goals.
Scenario asks what else may happen:

- Which assumptions is the analysis built on?
- Which people, services and organisations depend on them?
- What changes **if** an assumption stops holding?
- What should happen **when** a defined signal appears?
- Which action is proportionate, accountable and reviewable?

Scenario keeps the analytical state structured rather than hiding it inside a chat
transcript. Models may propose interpretations, but Scenario validates state changes
and preserves a human approval boundary.

## A report a team can act on

The [citizen-grievance triage example](examples/citizen-triage-report.html) produces:

- a ranked impact map,
- evidence with supporting and conflicting findings,
- IF and WHEN scenarios,
- observable triggers and response actions,
- historical analogy with explicit uncertainty,
- cross-domain bisociation candidates,
- a proposed way forward.

Numerical values rank impact and review priority. They are not probabilities or proof
of causality.

```mermaid
flowchart LR
    P[Project evidence] --> M[Structured model]
    M --> B[Baseline]
    B --> I[IF scenarios]
    M --> W[WHEN triggers]
    I --> R[Decision brief]
    W --> R
    R --> A[Human review and action]
    A --> M
```

## What's verified

The current Python prototype includes:

- immutable project, scenario and operation state;
- dependency tracing, comparison and deterministic replay;
- sourced evidence assessment and conflict visibility;
- SQLite persistence and legacy-schema migration;
- external updates and risk reassessment;
- historical-event transfer scoring;
- IF/WHEN scenarios, time horizons and response actions;
- human-reviewed bisociation candidates;
- self-contained HTML decision reports;
- local Ollama and OpenAI-compatible API adapters;
- a CLI and deterministic mock provider for testing.

What it does **not** yet claim:

- market or product-market-fit validation;
- production readiness;
- proof of real-world causal relationships;
- autonomous or validated AI-generated decisions;
- replacement of domain experts, governance or legal review.

## Run locally

Requires Python 3.11 or newer.

```sh
python3 -m pip install -e .
python3 -m unittest discover -s backend/tests -v
python3 examples/citizen_triage_demo.py
```

A small, local, **human-reviewed** project workflow is also available:

```sh
scenario init my-project.toml
# Edit the project definition; verify its assumptions, links and sources.
# Only then set [project] review_status = "approved".
scenario validate my-project.toml
scenario report my-project.toml example_assumption --output baseline.html
scenario compare my-project.toml example_assumption --status challenged --output comparison.html
```

Replace `example_assumption` with an assumption ID in your own model. `init` and
report generation refuse to overwrite existing files; choose a fresh output path.
Drafts are rejected by `validate`, `report` and `compare` until the review marker
is explicitly changed. The marker records an
acknowledgement, **not** evidence that the assertions are true or a compliance
certification. `compare` shows the changed assumption and structurally reachable
paths; it does not recalculate a forecast for the alternative. Never publish
confidential project definitions or personally identifying data.

Open `examples/citizen-triage-report.html` in a browser.

## Local desktop workbench

[Scenario Workbench](workbench/README.md) is a Rust/Tauri desktop prototype for
creating and reviewing local project definitions, validating them with the
Python core, producing baseline reports and structural comparisons, and asking a
local model about a reviewed brief. Its interface follows the system language
(Swedish or English, with English fallback). The EU AI Act perspective is opt-in
and uses a fetched Commission overview, not the full regulation; a small local
model may time out on that source. The app uses the current Scenario checkout and
a local Ollama server; it is not yet a packaged standalone application.

Ask a local Ollama model about a serialized report context:

```sh
scenario ask report-context.json "What should the team decide next?" \
  --provider ollama --model qwen3
```

Opt into a sourced **EU AI Act perspective** when asking about a report:

```sh
scenario ask report-context.json "Which EU AI Act questions need review?" \
  --provider ollama --model qwen3 --eu-ai-act
```

With `--eu-ai-act`, Scenario fetches the [European Commission policy overview](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai)
before the model call, includes its extracted main text and URL in the request,
and returns retrieval time and content hash in `source_context`. If it cannot
fetch usable HTML, it stops instead of pretending the source was read. Without
the switch, no page is fetched. The same opt-in is available to integrations via
`ScenarioHarness.ask_report(..., eu_ai_act=True)` and
`propose_project_draft(..., eu_ai_act=True)` and
`propose_external_update(..., eu_ai_act=True)`. This is a prompt-and-source mode,
**not** a legal compliance assessment: the overview is not the full regulation,
and model citations and interpretations still require human verification. The
`mock` provider only demonstrates wiring; it does not analyze the policy.

The default Ollama endpoint is `http://127.0.0.1:11434/v1`. An OpenAI-compatible
endpoint can be selected with `--provider api --base-url URL`. Credentials come from
`SCENARIO_API_KEY` unless another environment variable is selected.

## Architecture

```text
Interfaces
  CLI · Tauri workbench · HTML report · future web/API

Scenario harness
  model routing · structured operations · validation · human approval

Analytical core
  entities · dependencies · evidence · scenarios · history · actions

Providers
  deterministic mock · local Ollama · OpenAI-compatible APIs
```

The provider layer returns proposals. Scenario remains responsible for validation,
versions, persistence and approval.

## Project status

Scenario is an active research prototype. The strongest current target is
public-sector teams assessing AI-supported decisions, but the user segment and
market need remain hypotheses.

See the [current roadmap](docs/roadmap.md) and
[market validation guide](docs/market-validation.md). Archived sprint and funding
notes are in [docs/archive/](docs/archive/).

## External-issue pilot

The [AIA #1124 pilot](examples/aia_issue_1124/README.md) records a bounded
comparison of an ordinary review and a Scenario-assisted review, plus a manual
web-UI check and [feedback to the upstream maintainers](https://github.com/canada-ca/aia-eia-js/issues/1124#issuecomment-7554029441).
It does **not** show that Scenario gives better feedback than ordinary review.
The model remains an unreviewed exploratory draft, not an approved report.

## Contribute

The highest-value contributions are:

- an anonymised workflow or project for evaluation;
- a comparison with an existing risk, foresight or governance tool;
- domain expertise about consequences and affected groups;
- a historical event with verifiable evidence;
- a reproducible code issue or focused test.

Read [CONTRIBUTING.md](CONTRIBUTING.md). Use GitHub Discussions for general research.
Do not publish confidential data, personal information or security-sensitive material.

## License

Source code and documentation are licensed under
[Apache-2.0](LICENSE). The license does not grant rights to the Scenario name or
branding.
