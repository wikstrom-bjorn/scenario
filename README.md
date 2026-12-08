# Scenario

Scenario is a concept for an AI-assisted scenario intelligence platform. It aims to
help teams explore alternative futures, challenge assumptions and trace potential
consequences through a structured, versioned analytical model.

## Project documents

- [Project description](./%23!%20Project%20description.md) — vision, problem, principles
  and product direction.
- [Technical architecture and MVP development](./Technical%20Architecture%20%26%20MVP%20Development%20.md)
  — architecture, data model, staged roadmap and validation criteria.

## Current status

Core MVP prototype: immutable project and scenario states, counterfactual branches,
dependency impact tracing, comparison and operation replay. Persistence, web UI and
AI integrations are not implemented yet.

## Run the Core tests

```sh
PYTHONPATH=backend/src python3 -m unittest discover -s backend/tests -v
```
