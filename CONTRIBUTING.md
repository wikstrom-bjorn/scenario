# Contributing to Scenario

Thanks for your interest. Scenario is an early prototype; the highest-value
contributions help validate the problem and analytical model before adding platform
features.

## Ways to contribute

- Describe a real, non-confidential workflow for scenario or consequence analysis.
- Challenge an assumption in the project model or explain where the prototype is
  misleading.
- Report a reproducible bug.
- Propose a small, focused code change with a test.
- Offer domain expertise, a research collaboration or a pilot opportunity through
  [GitHub Discussions](https://github.com/wikstrom-bjorn/scenario/discussions).

Please avoid sharing confidential project data, security-sensitive material or personal
information in public issues and discussions.

## Development

Requirements: Python 3.11 or newer. The current Core tests use only the Python standard
library.

```sh
PYTHONPATH=backend/src python3 -m unittest discover -s backend/tests -v
```

For code changes:

1. Keep the domain core independent of web frameworks, databases and AI providers.
2. Preserve immutable scenario states and deterministic operation replay.
3. Keep analytical claims, their rationale and uncertainty visible; do not present graph
   reachability as proof of causality.
4. Add or update a focused test for changed behaviour.
5. State clearly what has and has not been validated.

By submitting a contribution for inclusion, you agree that it is offered under the
repository's Apache-2.0 license, subject to that license's terms.

For private project, research or pilot inquiries, see the contact address in the
[README](README.md).
