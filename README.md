<p align="center">
  <img src="https://raw.githubusercontent.com/wikstrom-bjorn/scenario/main/docs/assets/scenario-hero.svg" alt="Scenario — explore what could change" width="100%">
</p>

<h3 align="center">Keep your AI impact assessment true after go-live.</h3>

<p align="center">
  When an assumption behind an AI system changes, Scenario shows which parts of your
  EU AI Act fundamental rights impact assessment (FRIA) to revisit, and why.
</p>

<p align="center">
  <a href="https://wikstrom-bjorn.github.io/scenario/demo/fria-after-change.html"><b>Live demo</b></a> ·
  <a href="https://wikstrom-bjorn.github.io/scenario/">Website</a> ·
  <a href="#try-it-in-one-minute">Try it</a> ·
  <a href="https://github.com/wikstrom-bjorn/scenario/issues/new?template=pilot-or-partnership.yml">Pilot or partner with us</a>
</p>

<p align="center">
  <a href="https://github.com/wikstrom-bjorn/scenario/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/wikstrom-bjorn/scenario/actions/workflows/tests.yml/badge.svg"></a>
  <a href="https://pypi.org/project/scenario-harness/"><img alt="PyPI" src="https://img.shields.io/pypi/v/scenario-harness"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-176b55">
  <a href="https://github.com/wikstrom-bjorn/scenario/blob/main/LICENSING.md"><img alt="License EUPL-1.2" src="https://img.shields.io/badge/license-EUPL--1.2-176b55"></a>
</p>

---

## The problem

Public bodies that deploy high-risk AI in the EU, for example to assess eligibility for
public benefits, must carry out a fundamental rights impact assessment before first use
([AI Act, Article 27](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)). They must also
update it when any of its elements **has changed or is no longer up to date**.

The assessment is written once. The assumptions behind it keep moving: staffing,
applicant mix, the provider's model version, complaint volumes. Nobody gets a signal
when the document quietly stops being true.

**Why now:** the Digital Omnibus moved the Annex III high-risk obligations to
**2 December 2027**, and the European Commission published a
[draft FRIA template](https://digital-strategy.ec.europa.eu/en/news/commission-seeks-feedback-draft-template-fundamental-rights-impact-assessment-under-ai-act)
in November 2026. The template standardises the record. Scenario keeps it current.

## What Scenario does

1. **Model what the assessment rests on.** Assumptions, variables, consequences, risks,
   response actions and IF/WHEN scenarios, in a plain TOML file your team owns.
2. **Link each Article 27(1) element to that model.** Processes, period of use,
   affected groups, risks of harm, human oversight, and measures if risks materialise.
3. **Change an assumption and get the review list.** Scenario traces every reachable
   dependency and marks each element as *current*, *review required* or *missing*,
   with the path that explains why.

<p align="center">
  <a href="https://wikstrom-bjorn.github.io/scenario/demo/fria-after-change.html">
    <img src="https://raw.githubusercontent.com/wikstrom-bjorn/scenario/main/docs/assets/fria-currency-check.png" alt="FRIA currency check: 5 of 6 Article 27(1) elements need review after case officer review capacity changes" width="85%">
  </a>
  <br><sub>Fictional demo case: a municipality's intake-flagging system for financial assistance.</sub>
</p>

## Try it in one minute

```sh
uvx --from scenario-harness scenario demo --open
```

or with pip:

```sh
pip install scenario-harness
scenario demo --open
```

This writes a fictional case and three reports to `./scenario-demo/`: a decision brief,
a FRIA baseline and a FRIA check after the case officers' review capacity no longer holds.

Run the check on your own model:

```sh
scenario init my-system.toml          # commented template, starts as a draft
# edit it, link a [fria] table, review every statement, then set review_status = "approved"
scenario fria my-system.toml --changed a_review_capacity --output fria.html --json fria.json
```

The demo file [`ekbacka_fria.toml`](backend/src/scenario_core/demo/ekbacka_fria.toml)
shows the full format.

## Why teams can trust the output

- **Traceable, not a black box.** Deterministic dependency tracing, immutable states
  and replayable history. Language models may propose changes; they never apply them.
- **Human approval gate.** Drafts are refused until an accountable person marks the
  model as reviewed. The marker records an acknowledgement, not proof.
- **Local-first.** SQLite, plain files and optional local models through Ollama.
  Citizen data never needs to leave your infrastructure.
- **Honest by design.** Reachability is a prompt for human review, not proof of harm.
  Scores rank priorities; they are not probabilities.

## Beyond the FRIA

The same core produces full decision briefs. See the
[citizen-grievance triage example](https://wikstrom-bjorn.github.io/scenario/examples/citizen-triage-report.html),
which contains:

- ranked impact paths, with confidence kept separate from severity,
- evidence quality and conflicting sources,
- IF/WHEN scenarios with triggers and response actions,
- historical analogies and cross-domain candidates, all marked for human review.

```sh
scenario report my-system.toml a_review_capacity --output brief.html
scenario compare my-system.toml a_review_capacity --status challenged --output comparison.html
scenario ask context.json "What should the team decide next?" --provider ollama --model qwen3
```

`ask` can optionally fetch the European Commission's AI Act overview (`--eu-ai-act`) and
records its URL, retrieval time and hash. It is a sourced prompt mode, not legal advice.
OpenAI-compatible endpoints are supported with `--provider api --base-url URL`.

## Where it stands

| | |
|---|---|
| **Working** | Modelling, dependency tracing, evidence and scenario layers, decision briefs, the Article 27 currency check, CLI, 95 automated tests |
| **Shown publicly** | An [external-issue pilot](examples/aia_issue_1124/README.md) on the Government of Canada's Algorithmic Impact Assessment tool, including a finding that disproved our own hypothesis |
| **Not yet** | A pilot with a public body, production deployment, any legal or compliance certification |

Scenario does not classify whether your system is high-risk, does not replace legal
review and does not fill in the Commission's official template for you.

## Work with us

Scenario is built by **Base76 Research Lab** in Skåne, Sweden. We are looking for:

- **public-sector teams** preparing a FRIA who want to test Scenario on a bounded,
  anonymised case before December 2027;
- **advisers and integrators** who want a traceable "keep it current" layer in their
  AI Act services;
- **investors and acquirers** interested in the wedge.

**Contact:** Björn Wikström, founder — [bjorn@bjornwikstrom.com](mailto:bjorn@bjornwikstrom.com) ·
[LinkedIn](https://www.linkedin.com/in/wikstrombjorn/)

You can also open a [public inquiry](https://github.com/wikstrom-bjorn/scenario/issues/new?template=pilot-or-partnership.yml)
or join the [research discussion](https://github.com/wikstrom-bjorn/scenario/discussions/1).
Please do not send confidential project details or personal data in a first message.

## Develop

```sh
python3 -m pip install -e .
python3 -m unittest discover -s backend/tests -v
```

Architecture: interfaces (CLI, HTML reports) → harness (routing, validation, human
approval) → analytical core (entities, dependencies, evidence, scenarios, FRIA) →
providers (deterministic mock, Ollama, OpenAI-compatible). See
[CONTRIBUTING.md](CONTRIBUTING.md), the [roadmap](docs/roadmap.md) and the
[technical architecture](docs/technical-architecture.md).

## License

From version 0.4.0, Scenario is licensed under the
[European Union Public Licence v1.2 (EUPL-1.2)](https://github.com/wikstrom-bjorn/scenario/blob/main/LICENSE), the European Commission's
open-source licence. Running it inside your own organisation is unrestricted. If you
distribute a modified version or offer it as an online service, you share your changes
under the same terms.

**Commercial licences** are available for organisations that want to embed Scenario in a
proprietary product or service without those obligations: contact
[bjorn@bjornwikstrom.com](mailto:bjorn@bjornwikstrom.com). Versions up to and including
0.3.0 remain available under Apache-2.0. See [LICENSING.md](https://github.com/wikstrom-bjorn/scenario/blob/main/LICENSING.md). The licence
does not grant rights to the Scenario or Base76 names or branding.
