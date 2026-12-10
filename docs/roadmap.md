# Roadmap

Scenario is developed through evidence gates, not feature volume. The current wedge
is narrow on purpose: **keeping AI Act Article 27 fundamental rights impact
assessments (FRIAs) current** for public-sector deployers ahead of
2 December 2027.

## Done

- Deterministic core: immutable states, dependency tracing, comparison, replay.
- Evidence, IF/WHEN scenarios, response actions, historical and cross-domain layers.
- Human approval gate for project definitions.
- Self-contained HTML decision briefs.
- Article 27(1) currency check: link FRIA elements to the model and see which ones a
  changed assumption makes due for review, with traced reasons (`scenario fria`).
- One-command demo (`scenario demo`) and a public website with live reports.

## Now (December 2026 – January 2027)

- Submit public feedback on the Commission's draft FRIA template (deadline
  15 January 2027), focused on how and when assessments should be revisited.
- Map Scenario's FRIA export to the template's final structure once it is adopted.
- Talk to public-sector teams and their advisers; record disconfirming evidence.

## Next: one real pilot (gate: pilot-ready)

1. One public-sector team runs an anonymised FRIA draft through Scenario alongside its
   current process.
2. Measure: missed dependencies, time to reassessment, whether reviewers understand
   the flags.
3. Build only what that pilot needs. Likely candidates: an editor that is friendlier
   than raw TOML, versioned FRIA history, export to the official template format.

## Later (only with demonstrated demand)

Shared workspaces, access control, deployment packaging, monitoring connectors that
turn change signals into review prompts automatically. Multi-agent analysis, hosted
collaboration and advanced simulation stay behind demonstrated user demand.

## Release gates

| Gate | Evidence required |
|---|---|
| Technical prototype | Deterministic tests, persistence and reproducible reports — **met** |
| Pilot-ready | A specific team can use and correct a bounded case |
| Product candidate | The result changes or improves a real FRIA workflow |
| Production | Security, access, deployment, retention and support requirements are met |
