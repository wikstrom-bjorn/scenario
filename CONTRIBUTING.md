# Contributing to Scenario

Scenario is a research prototype. The most useful contributions make the analytical
method more accurate, inspectable or usable in a real, non-confidential workflow.

## Where to contribute

- Share a workflow, historical event or domain model with synthetic or anonymised data.
- Challenge a claim, uncertainty classification or causal interpretation.
- Compare Scenario with an existing risk, foresight, governance or reporting method.
- Report a reproducible bug.
- Offer a small, focused code change with tests.
- Propose a bounded pilot through
  [GitHub Discussions](https://github.com/wikstrom-bjorn/scenario/discussions).

Do not include confidential records, credentials, personal data or
security-sensitive architecture in public contributions.

## Development

Requirements: Python 3.11 or newer.

```sh
python3 -m pip install -e .
python3 -m unittest discover -s backend/tests -v
```

Run lint on changed Python files:

```sh
uvx ruff check backend/src/scenario_core backend/tests
```

## Design rules

1. The analytical core must remain usable without an AI provider.
2. Providers return proposals; Scenario validates and records approved changes.
3. Project and scenario states remain immutable and replayable.
4. Evidence, rationale, uncertainty and model limitations stay visible.
5. Graph reachability is not presented as proof of causality.
6. A score must state what it ranks and must not masquerade as probability.
7. Add a focused test for every changed behaviour.
8. Do not commit generated databases, reports with sensitive data or local credentials.

## Pull requests

Keep the change narrow and explain:

- the user or analytical problem;
- what changed;
- what was not addressed;
- how it was verified;
- what evidence or assumptions remain uncertain.

## Licensing of contributions

Scenario is licensed under the [EUPL-1.2](LICENSE) and is also offered under separate
commercial licences (see [LICENSING.md](LICENSING.md)). To keep that possible, every
contribution must come with a contributor licence agreement:

> By submitting a contribution, I confirm that I have the right to do so, and I grant
> Björn Wikström a perpetual, worldwide, non-exclusive, royalty-free, irrevocable licence
> to use, modify and relicense the contribution, including under licences other than the
> EUPL. My contribution remains available to everyone under the EUPL-1.2.

State in your pull request: "I agree to the contributor licence agreement in
CONTRIBUTING.md." Pull requests without that statement cannot be merged.
