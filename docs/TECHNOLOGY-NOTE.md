# Technology choice for Scenario

Keep Scenario in Python for the first user-facing prototype. Use the existing deterministic core in a single application with SQLite and server-rendered HTML. The first workflow should let a user change an assumption, trace its downstream consequences, and compare the resulting scenario with the baseline.

The current core already supports branching, impact tracing, comparison, and replay. Building the workflow on top of it lets us test whether users find traceable scenario analysis useful before investing in a port. [Scenario core](../backend/src/scenario_core/operations.py)

## When to revisit the choice

- **Ruby on Rails.** Reassess the web stack if project management, forms, and review workflows become the main development effort and Rails would materially simplify that work. Evaluate a Rails monolith and the cost of porting the core against the existing acceptance tests.
- **Rust.** Profile representative projects if tracing or recalculation becomes slow. Consider porting the measured bottleneck if algorithm and storage changes leave a performance requirement unmet. Verify that the port preserves results and replay behavior.

Both options are conditional. The default is to keep the Python monolith as long as it meets the product's needs.
