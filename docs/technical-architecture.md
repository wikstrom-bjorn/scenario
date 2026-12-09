# SCENARIO
## Technical Architecture & MVP Development Specification

**Project:** Scenario  
**Founder:** Björn Wikström  
**Version:** 0.1  
**Date:** 2026-12-08  
**Document type:** Technical Architecture & Product Specification  
**Status:** Initial Development Blueprint

---

# 1. Technical Objective

The objective is to develop Scenario as a modular, AI-assisted scenario intelligence platform.

The system must enable project teams to:

1. Create and describe projects.
2. Generate structured project analyses.
3. Identify assumptions, variables and dependencies.
4. Generate alternative scenarios.
5. Interact with scenarios through conversational Q&A.
6. Modify assumptions and variables.
7. Recalculate affected consequences.
8. Generate new scenario branches.
9. Compare alternative outcomes.
10. Preserve the history and evolution of the analysis.

The architecture must support future expansion into multi-agent intelligence, external knowledge acquisition, continuous monitoring and advanced simulation.

The initial implementation should prioritise a reliable analytical foundation over a large number of AI features.

# 2. Architectural Principles

The following principles govern development.

### 2.1 Model-independent architecture

Scenario must not depend on one specific AI provider or model.

It should support:
- Local language models.
- Cloud-based models.
- Multiple AI providers.
- Different models for different analytical roles.
- Simultaneous or sequential model execution.

### 2.2 Structured analytical state

The project, assumptions, variables, dependencies and scenarios must exist as structured data.

The AI must not be the sole repository of analytical knowledge.

### 2.3 Reproducibility

Every analytical operation must be traceable.

The system must preserve:
- Original assumptions.
- Subsequent modifications.
- Model outputs.
- Evidence sources.
- Project-model versions.
- Scenario versions.
- User decisions.

Approved analytical changes create new immutable states. Existing states are never
silently overwritten. Project-model state and scenario state have separate version
identities: a scenario branch references the project-model version it was based on,
while scenario-specific changes create new versions within that branch. A later
project-model change does not rewrite existing scenario states.

### 2.4 Incremental recalculation

When a variable changes, Scenario should identify which dependent components require
structural recalculation and which conclusions require analytical reassessment.

These are separate processes:
- **Dependency Recalculation** updates deterministic relationships and derived values.
- **Analytical Reassessment** requests a new evaluation of affected qualitative
  conclusions, evidence-dependent claims or hypotheses.
- Unrelated components remain unchanged.

The system must not regenerate every conclusion whenever one input changes.

### 2.5 Human oversight

The system provides decision support, not autonomous decision authority.

Users must be able to inspect, challenge and override analytical conclusions.

### 2.6 Separation of evidence and hypotheses

Every conclusion must be distinguishable as evidence-based, model-derived, expert-assessed or hypothetical.

### 2.7 Separation of analytical operations and language interaction

All analytical operations must be executable independently of the conversational
interface. The Dialogue Engine is an interface to the analytical system, not the
analytical system itself.

The same validated operations must be available to the direct user interface, API
integrations and future automated or multi-agent workflows. Examples include
`create_scenario()`, `modify_variable()`, `challenge_assumption()`,
`trace_consequence()` and `compare_scenarios()`. The language model may propose an
operation, but the analytical service validates and executes it under applicable
permissions and approval rules.

# 3. System Architecture

The system is divided into eight primary layers.

## Layer 1: User Interface

The primary interface through which project teams interact with Scenario.

Components:
- Project Dashboard.
- Project Creation.
- Analysis Overview.
- Scenario Explorer.
- Interactive Dialogue.
- Variable Editor.
- Scenario Comparison.
- Evidence Viewer.
- History and Version Control.

The interface should make the analytical structure visible rather than presenting everything as conversational text.

## Layer 2: Application Backend

Responsible for:
- Project management.
- User authentication.
- Permissions.
- API endpoints for structured analytical operations.
- Workflow orchestration.
- Background tasks.
- Session management.

Analytical operations must be callable independently of the dialogue interface. The
dialogue layer, direct UI and integrations use the same validated operation contracts.

## Layer 3: Project Intelligence

Maintains the structured understanding of each project.

Components:
- Project Model.
- Assumption Registry.
- Variable Registry.
- Stakeholder Registry.
- Dependency Registry.
- Constraint Registry.

## Layer 4: Scenario Intelligence

The core analytical engine.

Components:
- Scenario Generator.
- Scenario Branch Manager.
- Consequence Engine.
- Dependency Graph.
- Counterfactual Engine.
- Scenario Comparison Engine.
- Impact Assessment.

## Layer 5: AI Orchestration

Coordinates AI models and analytical roles.

Components:
- Model Router.
- Prompt and Context Manager.
- Agent Orchestrator.
- Structured Output Validator.
- Analytical Critic.
- Dialogue Engine.

The dialogue layer proposes or invokes analytical operations through the same validated
operation API used by other interfaces. It must not own or mutate analytical state
directly.

## Layer 6: Evidence & Knowledge

Responsible for gathering, evaluating and connecting information.

Components:
- Knowledge Acquisition.
- Document Processing.
- Research Retrieval.
- Source Registry.
- Evidence Evaluation.
- Knowledge Index.
- Temporal Knowledge Tracking.

## Layer 7: Continuous Intelligence

Supports recurring assessments and external monitoring.

Components:
- Scheduled Monitoring.
- Change Detection.
- Risk Reassessment.
- Scenario Revalidation.
- Notifications.

## Layer 8: Data & Infrastructure

Provides persistent storage and computational resources.

Components:
- Relational Database.
- Graph Representation.
- Document Storage.
- Vector Search.
- Event and Audit Log.
- Model Provider Integrations.

# 4. Core Data Model

The data model is the most important part of the initial implementation.

The following entities form the foundation.

### Project

Represents the project being analysed.

Fields:
- project_id
- name
- description
- objectives
- domain
- stakeholders
- constraints
- created_at
- updated_at

### Project Model State

Represents an immutable, versioned state of the shared project model.

Fields:
- project_state_id
- project_id
- parent_project_state_id
- version
- state_snapshot or equivalent immutable change set
- change_summary
- created_by
- created_at

Every approved change to shared project assumptions, variables, constraints or
dependencies creates a new project-model state. The current state is a pointer to the
latest approved version; older versions remain readable and reproducible.

### Assumption

Represents a condition believed to be true or expected to hold.

Fields:
- assumption_id
- project_id
- statement
- category
- source
- confidence
- status
- validity_period
- created_at

Possible statuses:
- Active
- Challenged
- Invalidated
- Unverified
- Replaced

### Variable

Represents a condition that can influence the project or a scenario.

Fields:
- variable_id
- project_id
- name
- description
- variable_type
- current_value
- possible_values
- uncertainty
- unit
- source

Variables should support:
- Boolean values.
- Numeric values.
- Categorical values.
- Qualitative conditions.
- Time-dependent values.

### Dependency

Represents an analytical claim about a relationship between two or more elements; it
does not, by itself, establish that the relationship is causally true.

Fields:
- dependency_id
- source_entity
- target_entity
- relationship_type
- influence_direction
- polarity
- strength_or_magnitude
- conditions
- direct_or_indirect
- rationale
- evidence_references
- confidence_or_uncertainty
- claim_status

The record must distinguish observed or evidence-supported relationships from
model-derived, expert-assessed and hypothetical claims. Users should be able to inspect
why a relationship is proposed and under which conditions it is expected to apply.

### Scenario

Represents one possible development path and an immutable versioned analytical state.

Fields:
- scenario_id
- project_id
- base_project_state_id
- parent_scenario_id
- parent_scenario_version_id
- scenario_version
- title
- description
- triggering_conditions
- assumptions
- variable_state
- probability_assessment
- confidence_level
- impact_assessment
- time_horizon
- status
- created_at

Changes within a scenario create a new scenario version or child branch; they do not
overwrite an existing version. Each scenario version remains linked to the exact
project-model state on which it was based.

### Consequence

Represents an identified outcome resulting from a scenario.

Fields:
- consequence_id
- scenario_id
- description
- consequence_type
- severity
- affected_entities
- causal_relationships
- time_horizon
- evidence
- uncertainty

### Evidence

Represents information supporting or challenging an analytical conclusion.

Fields:
- evidence_id
- source
- source_type
- publication_date
- retrieval_date
- content_reference
- reliability_assessment
- related_entities
- supporting_claims
- contradicting_claims

### Risk Assessment

Represents a risk linked to one or more project-model entities and affected groups.

Fields:
- risk_id
- description
- related_entity_ids
- affected_groups
- status
- mitigation
- residual_risk
- review_note
- evidence_references

Statuses are `UNASSESSED`, `NEEDS_REVIEW`, `MITIGATED`, `ACCEPTED` and `UNRESOLVED`.
Mitigated risks require a recorded mitigation; accepted risks require a residual-risk
note. Reassessment creates a new project-model state; earlier decisions remain
available for comparison.

### External Update

Represents a manually recorded external insight or change that may affect the project.

Fields:
- update_id
- summary
- source_reference
- affected_entity_ids
- recorded_at

An update must be linked to one or more entities in the current project model. Its
source and timestamp are preserved so that later reviews can establish what prompted
the reassessment.

### Scenario Event

Represents an immutable record of a proposed, approved or rejected analytical operation.

Fields:
- event_id
- project_id
- scenario_id
- project_state_id
- scenario_version_id
- event_type
- previous_state
- new_state
- initiated_by
- approval_status
- operation_result
- timestamp
- resulting_changes

### Dialogue Session

Represents an interactive session with Scenario.

Fields:
- session_id
- project_id
- user_id
- scenario_context
- project_state_id
- scenario_version_id
- conversation_history
- created_at

The dialogue session must reference the exact project-model state and scenario version
it used. A later model change must not silently change the meaning of an earlier
conversation.

# 5. Scenario Engine

The Scenario Engine is the central computational component.

Its primary responsibility is to transform project information and user-defined conditions into structured alternative scenarios.

## 5.1 Baseline Generation

When a project is submitted, the engine:

1. Extracts project objectives.
2. Identifies relevant stakeholders.
3. Identifies assumptions.
4. Extracts variables.
5. Identifies dependencies.
6. Identifies uncertainties.
7. Generates an initial scenario.
8. Identifies potential consequences.

The result is a baseline analytical model.

## 5.2 Scenario Branching

Each new scenario should be linked to its parent scenario.

For example:

Project
- Baseline
  - Scenario A: Expected development
  - Scenario B: Technical failure
  - Scenario C: Organisational dependency
  - Scenario D: Regulatory change

Scenario C can subsequently produce:

- Scenario C1: Gradual competence loss.
- Scenario C2: Complete operational dependency.
- Scenario C3: Loss of human oversight.

The original scenario must remain unchanged.

New scenarios represent alternative states rather than modifications that silently overwrite earlier analyses.

## 5.3 Counterfactual Processing

When a user introduces a hypothetical condition, the engine must:

1. Interpret the question.
2. Identify the affected assumption or variable.
3. Determine whether the change is hypothetical or intended as a permanent model modification.
4. Create a new scenario state.
5. Recalculate relevant dependencies.
6. Identify affected consequences.
7. Generate additional outcomes.
8. Validate the new analytical state.
9. Present the result to the user.

The operation must distinguish structural recalculation from analytical reassessment:

| Affected element | Handling |
|---|---|
| Direct dependency | Update the affected relationship or state deterministically where defined. |
| Derived variable | Recalculate using its explicit rule or formula. |
| Qualitative consequence | Request a new analytical assessment and retain its provenance. |
| Evidence-dependent conclusion | Recheck whether the cited evidence still supports the claim. |
| Unrelated component | Preserve unchanged in the new state. |

Deterministic updates may be applied by the Scenario Engine. AI reassessments are
proposals tied to the new state; they must not silently replace prior conclusions.
The system records which elements were recalculated, reassessed, retained or left
unresolved, and why.

Example:

User:

"What happens if human oversight disappears after five years?"

The engine should identify:
- The human oversight assumption.
- The affected decision-making process.
- Dependencies on human competence.
- Potential changes in organisational responsibility.
- New technical and institutional vulnerabilities.

The result is a new scenario branch.

## 5.4 Recursive Exploration

Scenario should be capable of generating further scenarios from newly discovered consequences.

However, recursive exploration must be controlled.

The engine should support:
- Maximum exploration depth.
- Maximum scenario count per operation.
- Relevance thresholds.
- Duplicate detection.
- User-defined stopping conditions.
- Prioritisation by potential impact and uncertainty.

This prevents uncontrolled scenario proliferation.

## 5.5 External Update and Risk Reassessment

The initial update workflow is manually initiated; it does not claim to monitor the
external environment automatically.

When a user records a new external update, the engine must:

1. Validate its source, timestamp and affected project-model entities.
2. Trace the declared downstream dependencies from those entities.
3. Identify connected risk assessments, including their affected groups.
4. Mark only those risk assessments as needing review in a new project-model state.
5. Preserve the previous state, update record and existing mitigation details.

A completed review creates another project-model state and records a review note.
Mitigated risks must include the mitigation; accepted risks must include the residual
risk. The engine reports affected paths but does not infer that a risk is true, assign
a probability, or claim that all relevant risks have been found.

**Validation criterion:** A dated, sourced update linked to one model entity marks
connected risks for review, leaves unrelated risks unchanged and preserves the earlier
state. A subsequent review records its disposition and mitigation or residual risk in
a new state.

# 6. Dependency Graph

The Dependency Graph represents relationships between assumptions, variables, scenarios and consequences.

It should support directed relationships and conditional dependencies.

Example:

Human Oversight
→ Organisational Competence
→ Error Detection Capacity
→ System Reliability
→ Institutional Trust

If Human Oversight changes, the system identifies the potentially affected downstream elements.

Every edge is an analytical claim, not an established causal fact. It must include its
rationale, direction or polarity, applicable conditions, supporting or contradicting
evidence, uncertainty and claim status. The interface must distinguish documented
relationships from hypotheses and model proposals; a graph visualisation must not imply
more certainty than its underlying claims warrant.

The initial implementation should use a graph abstraction backed by relational database tables.

This avoids introducing a separate graph database before its benefits are demonstrated.

A dedicated graph database can be considered later if the complexity and query requirements justify it.

# 7. Dialogue Engine

The Dialogue Engine provides the interactive interface.

It must do more than retrieve information and generate conversational responses.

It must translate user questions into structured analytical operations.

## 7.1 Dialogue Processing

Each user message passes through the following stages:

1. Intent identification.
2. Entity and variable identification.
3. Context retrieval.
4. Analytical operation selection.
5. Scenario Engine execution.
6. Result validation.
7. Natural-language explanation.

Supported operations:

- ASK: Request information.
- CHALLENGE: Question an assumption.
- MODIFY: Change a variable.
- REMOVE: Remove a condition.
- INTRODUCE: Add a new condition.
- COMPARE: Compare scenarios.
- EXPLORE: Generate alternative scenarios.
- TRACE: Follow a consequence chain.
- EVALUATE: Reassess an outcome.
- RESTORE: Return to an earlier scenario state.

## 7.2 Example Dialogue

Project team:

"What happens if variable Z never materialises?"

Scenario:

"Variable Z is currently an active assumption in the baseline scenario. Removing it affects three dependent elements.

The most significant potential consequences are:

1. Reduced organisational capacity.
2. Increased dependency on automated processes.
3. Reduced ability to identify and correct system failures.

This creates two additional scenarios worth investigating."

Project team:

"What happens if both X and Z fail simultaneously?"

Scenario:

"Combining these conditions introduces a new scenario in which the system may continue operating despite losing two important safeguards.

I have created an alternative scenario and identified four additional consequences.

Would you like to examine the organisational, technical or societal implications first?"

The system must maintain the distinction between explaining a hypothetical change and actually committing that change to the project model.

# 8. AI Orchestration

The architecture must support different AI models without tying analytical functionality to a specific provider.

Initial analytical roles:

| Role | Responsibility |
|---|---|
| Project Analyst | Understands the project |
| Technical Analyst | Evaluates architecture and technical risks |
| Adversarial Analyst | Searches for vulnerabilities and failure modes |
| People and Service Impact Analyst | Evaluates effects on people, groups, roles and services |
| Assumptions and Accountability Analyst | Challenges assumptions and clarifies responsibility |
| Scenario Analyst | Generates alternative futures |
| Auditor | Reviews evidence and reasoning |

For the MVP, these roles can be implemented as separate analytical tasks using one or two models.

A multi-model architecture should be introduced when there is a clear measurable benefit.

The orchestration layer must provide:
- Provider abstraction.
- Model selection.
- Structured output.
- Retry handling.
- Context management.
- Token and cost tracking.
- Execution logging.

# 9. Probability and Impact Assessment

Scenario must not confuse possibility with probability.

The initial system should distinguish between:

- Possible.
- Plausible.
- Evidence-supported.
- Model-estimated.
- Statistically estimated.

Probability estimates should only be generated when a defensible method and sufficient information exist.

Otherwise, the system should explicitly report that probability cannot currently be established.

Uncertainty should be recorded by source and type, rather than reduced to a single
confidence value:

- **Epistemic uncertainty:** uncertainty caused by missing or incomplete knowledge.
- **Aleatory uncertainty:** inherent variability in the system or process.
- **Model uncertainty:** uncertainty in the model structure, relationships or methods.
- **Scenario uncertainty:** uncertainty about which alternative future path will occur.

An analysis may have more than one uncertainty type. The system should preserve the
reason for uncertainty and avoid converting it into a probability unless a defensible
method supports that conversion.

Impact assessment should consider multiple dimensions:

- Technical.
- Economic.
- Organisational.
- Human.
- Social.
- Political.
- Ethical.
- Environmental.

A scenario may have low estimated probability but extremely high potential impact.

These dimensions should remain independently visible rather than being hidden in one aggregate risk score.

> **Implementation note (2026-12-09):** the first prototype of `rank_impact_paths` /
> `prioritize_future_scenarios` violated this principle — it multiplied confidence
> factors along a dependency chain and called the result "impact," so a long,
> low-confidence chain to a severe outcome scored the same as a short,
> low-confidence chain to a trivial one. `scenario_core.operations` now tracks
> `confidence_index` and `severity_index` separately (via `Dependency.severity`),
> combines them into `impact_index` only as a last step, and exposes both numbers
> in the report and the model-chat context — not just the product. Scoring
> constants also moved into an overridable `ScoringWeights` object, and
> `assess_scenario_priority_sensitivity` reports whether a scenario's rank holds
> under reasonable variation of those weights. The full technical-dimension
> breakdown above (economic, organisational, human, social, political, ethical,
> environmental) is not yet modeled — `severity` is currently a single
> author-assessed number per dependency, not a vector across these dimensions.

# 10. Suggested Technology Stack

The technology stack should prioritise maintainability, modularity and model independence.

| Component | Initial technology |
|---|---|
| Backend | Python + FastAPI |
| Data validation | Pydantic |
| Database | PostgreSQL |
| Initial local database option | SQLite |
| ORM | SQLAlchemy |
| Graph abstraction | NetworkX |
| Background tasks | Celery or equivalent |
| Frontend | React + TypeScript |
| UI framework | Tailwind CSS |
| Graph visualisation | React Flow |
| Vector search | pgvector |
| AI orchestration | Custom provider abstraction |
| Local inference | Ollama-compatible API |
| API documentation | OpenAPI |
| Testing | Pytest + frontend tests |
| Deployment | Docker Compose |

The system should be deployable locally and capable of later moving to hosted infrastructure.

No individual AI provider should be a mandatory dependency.

# 11. MVP Scope

The first version should demonstrate the fundamental value proposition without attempting to implement every planned capability.

The MVP should include six core functions.

### MVP-01: Project Creation

Users can create a project and provide:
- Project description.
- Objectives.
- Domain.
- Stakeholders.
- Known constraints.

The system generates a structured project representation.

### MVP-02: Initial Analysis

Scenario analyses the project and generates:
- Assumptions.
- Variables.
- Dependencies.
- Potential risks.
- Initial scenarios.
- Consequences.

The user can review and correct the extracted information.

### MVP-03: Scenario Explorer

Users can view:
- Baseline scenario.
- Alternative scenarios.
- Scenario relationships.
- Variables.
- Consequences.
- Dependencies.

A visual branching interface should make the scenario structure understandable.

### MVP-04: Interactive Dialogue

Users can chat with Scenario in the context of a selected project and scenario.

The system must support:
- Questions.
- Assumption challenges.
- Variable modifications.
- Counterfactual exploration.
- Scenario generation.
- Consequence tracing.

### MVP-05: Dynamic Recalculation

When a variable changes, the system identifies affected dependencies and generates an updated scenario.

Previous scenario states remain accessible.

### MVP-06: Reports and Comparison

Users can:
- Compare baseline and alternative scenarios.
- Review changed assumptions.
- Inspect consequences.
- Export structured reports.

# 12. MVP Acceptance Criteria

The MVP is considered functionally successful when the following conditions are met:

1. A user can create a project.
2. Scenario can generate a structured project model.
3. Assumptions and variables can be inspected and edited.
4. The system can identify relationships between variables.
5. The system can generate multiple alternative scenarios.
6. Users can challenge assumptions through natural-language dialogue.
7. Dialogue operations modify the underlying analytical model when explicitly requested.
8. Removing a variable produces a new scenario state.
9. Dependent consequences are reassessed.
10. New scenarios can be generated from the resulting consequences.
11. Previous states can be restored.
12. Scenario comparisons can be generated.
13. Important analytical conclusions can be traced to evidence or explicit assumptions.
14. The system distinguishes uncertainty from established information.

# 13. Development Roadmap

Before final MVP prioritisation, Scenario requires a bounded competitor and
environmental analysis. This analysis should produce a target-user decision, a
category comparison and a list of validated market assumptions.

## Step 0 — Market and Environment Discovery

Before implementation scope is fixed, establish:
- A list of direct and indirect competitors.
- Adjacent categories that serve the same user need.
- The target user's current workflow and substitutes.
- Buyer, procurement and approval roles.
- Mandatory security, privacy and sector requirements.
- Technology, policy, economic and societal trends affecting adoption.
- The strongest unmet need and Scenario's defensible differentiation.

Map competitors by analytical capability rather than only by brand: risk and GRC,
strategic foresight, project risk, business continuity, digital twins, policy modelling,
general AI assistants, consulting and internal spreadsheet/document workflows.

For every relevant alternative, document target users, use case, evidence handling,
dependency modelling, branching, recalculation, collaboration, auditability, deployment,
security, pricing and limitations.

The environmental analysis should use PESTLE or STEEP categories and connect every
finding to product, customer or technical consequences. The work must answer:

- Which buyer and smallest high-value domain should receive the MVP first?
- Which capabilities are table stakes?
- Which capabilities are genuinely differentiating?
- Which assumptions require customer validation?
- Which regulatory or security requirements are mandatory?
- What existing workflow must Scenario replace or integrate with?

**Validation criterion:** At least five representative target users or domain experts
can confirm the priority problem, and the competitive alternatives leave a clearly
identified gap that Scenario can demonstrate.

The MVP should be developed as a sequence of verifiable capability steps. Each step
must deliver a user-visible function and meet an explicit validation criterion before
development proceeds to the next step. The sequence prevents the project from becoming
a broad platform before the central analytical value has been proven.

The implementation should follow these steps:

### Initial Codebase Organization

Organise implementation by domain and responsibility rather than mirroring all eight
logical architecture layers. Start with a small modular monolith:

```text
backend/
  src/scenario_core/
    models.py
    operations.py
  tests/
    unit/
    integration/
    acceptance/
docs/
```

Keep `models.py` as the domain model and `operations.py` as the application use cases,
independent of HTTP, persistence and language-model providers. Add `api/`,
`infrastructure/`, a web application or additional packages when an actual use case
needs them; do not create empty packages in advance. This is an initial organization,
not a permanent constraint.

## Step 1 — Project Model

Develop:
- Project creation and editing.
- Objectives, stakeholders, constraints and sources.
- Assumption, variable and dependency registries.
- Immutable project-model states and an append-only operation history.
- A basic project overview.
- The structured application operations used by all interfaces.

Data model and operation implementation take priority over HTTP APIs and advanced user
interface features.
Define operation contracts such as `modify_variable()` and `challenge_assumption()` now,
even though the conversational interface is deferred.

**Validation criterion:** Two users can create, review and correct the same analytical
model without overwriting one another's changes. Earlier approved states can be
reopened and reproduced.

## Step 2 — Scenario Core

Develop:
- Baseline scenario generation.
- Two or more alternative scenario branches.
- Triggering conditions, time horizons and consequences.
- Counterfactual variable changes.
- Dependency impact tracing with an explanation path for each affected element.
- Comparison between a new branch and its source scenario.
- Replay of the approved operation chain from its original state.
- Immutable scenario versions linked to an exact project-model state.
- Preservation of parent scenarios when new branches are created.
- Limits for scenario count and recursive exploration depth.
- Explicit uncertainty type for each material conclusion where known.
- Risk assessments linked to affected entities and groups, with explicit review status,
  mitigation and residual-risk fields.
- Manual external-update records that trace affected dependencies and flag connected
  risks for reassessment in a new project-model state.

The initial engine should use deterministic model operations where possible. AI systems
generate and describe hypotheses, while the Scenario Engine controls branch structure,
state transitions and validation.

**Validation criterion:** The Core MVP end-to-end acceptance test below passes without
requiring AI generation, a web interface or external services.

### Core MVP End-to-End Acceptance Test

Given a project model containing the active assumption `Human oversight = active`,
variables for organisational competence, error-detection capacity and system
reliability, a consequence for institutional trust, and explicit dependency claims
linking them:

1. Create and retain an immutable baseline scenario.
2. Apply a counterfactual that invalidates human oversight in a new scenario branch;
   do not delete the assumption from the model.
3. Identify the affected downstream variables and consequences.
4. Explain the dependency path and the rationale and uncertainty attached to each
   relationship.
5. Compare the new branch with the original baseline.
6. Replay the recorded operations from the baseline and reproduce the same analytical
   state.
7. Verify that the baseline and unrelated model elements remain unchanged.
8. Record a sourced external update against a model entity, mark connected risks as
   needing review, and preserve unrelated risk assessments.
9. Complete the reassessment with a review note and mitigation or residual-risk
   disposition in a new immutable state.

The test must be deterministic and run without an AI provider. A qualitative
reassessment may be represented as pending; it must not be fabricated by deterministic
dependency traversal.

## Step 3 — AI-Assisted Model Extraction

Develop:
- AI-assisted extraction of assumptions, variables and dependencies from project text.
- User approval, editing and rejection of every proposed model change.
- Explicit provenance for model-derived proposals.
- Separation of evidence, assumptions, explicit hypotheses and uncertainties.

No AI output may modify the analytical state without a validated structured operation.

**Validation criterion:** Extraction is useful and largely correct for three to five
representative real projects. Every model change is attributable to an explicit user
action or approved proposal.

## Step 4 — Dependency Graph and Impact Recalculation

Develop:
- Visual representation of assumptions, variables, dependencies, scenarios and consequences.
- Dependencies represented as qualified analytical claims, with rationale, direction,
  conditions, evidence, uncertainty and claim status.
- Identification of directly and indirectly affected elements.
- Deterministic dependency recalculation for structural and derived changes.
- Separate analytical reassessment for affected qualitative or evidence-dependent claims.
- Preservation of unaffected analytical states.
- Detection of critical assumptions and potential tipping points.

The dependency graph may initially use NetworkX and React Flow as the implementation
representations. The graph should expose causal relationships rather than only labels.
Changing an input must not automatically prompt the AI to regenerate every consequence.
The Core MVP may begin with a small, deterministic graph traversal and structured
explanations; visualisation and broader recalculation rules are later enhancements.

**Validation criterion:** A user can explain why a consequence changed, and unrelated
parts of the analysis remain intact.

## Step 5 — Dialogue Interface

Develop:
- Natural-language questions about the active project and scenario.
- Counterfactual variable questions.
- Structured intent recognition.
- Preview of every proposed model operation.
- Explicit confirmation before model changes are applied.
- Contextual navigation between dialogue and analytical objects.

The dialogue engine should translate user intent into structured operations. It must
not present a text answer as an implemented model change.

**Validation criterion:** Dialogue can initiate model changes while the user remains
responsible for approval and review. Repeating a question against the same project
version produces a stable, traceable response.

## Step 6 — Reporting and Export

Develop:
- Exportable reports and richer comparison views. Baseline-versus-branch comparison is
  already required in the Core MVP.
- Changed assumptions and consequences.
- Independent technical, organisational, economic, human, social and ethical impacts.
- Early warning indicators.
- Preventive measures and residual risks.
- Structured export and report generation.

**Validation criterion:** An external reviewer can follow the evidence, assumptions,
uncertainties and scenario changes without using the chat interface.

## Step 7 — Multi-Perspective Intelligence

Develop:
- Separate analytical roles such as technical, organisational and societal analysis.
- Explicit disagreement and uncertainty between perspectives.
- An auditor role for evidence and reasoning review.
- Shared access to the same structured analytical model.
- Model routing only when it provides measurable analytical value.

The multi-agent layer is an optional quality enhancement, not the MVP foundation.
Additional roles should not introduce an unaudited separate interpretation of the
project state.

**Validation criterion:** The additional perspectives identify at least one relevant
issue missed by a single analytical pass. Added cost and latency are justified by
measured improvement.

## Step 8 — Continuous Intelligence

Develop:
- Relevant external source monitoring.
- Source reliability assessment.
- Change detection for assumptions and dependencies.
- Reassessment notifications.
- Versioned replacement or invalidation of earlier conclusions.
- Historical evaluation of earlier predictions against actual outcomes.

**Validation criterion:** The system identifies a real external change that materially
affects an existing analysis and links the change to the relevant assumptions,
scenarios and consequences.

Automated monitoring is a later capability. The manual update and reassessment workflow
in Step 2 establishes the versioning, traceability and review behaviour that monitoring
will use; automated feeds must not be built before that workflow is validated.

## Gate Criteria Between Steps

Development should not proceed only because a technical feature works. Each gate must
demonstrate a specific user capability:

| Gate | Required evidence |
|---|---|
| After Step 2 | Domain users understand and can correct the extracted model. |
| After Step 3 | Scenarios communicate risk more clearly than an equivalent static document. |
| After Step 4 | Users understand the causal and dependency logic behind recalculation. |
| After Step 5 | Dialogue saves time without hiding uncertainty or bypassing approval. |
| After Step 6 | External decision-makers can use the report without conversational context. |
| After Step 7 | Additional perspectives improve analytical coverage. |
| After Step 8 | Monitoring detects and explains relevant changes in time. |

The initial priority is Steps 1–3. Steps 1–3 prove that the central value proposition
works: project information becomes a structured model, assumptions and variables can
be inspected, and counterfactual changes produce traceable scenario branches. Evidence
acquisition, continuous monitoring and full multi-agent orchestration should remain
behind the Step 3 result until the central workflow is reliable.

# 14. Security and Governance

Scenario may process sensitive organisational information, technical architectures and security assessments.

The architecture must therefore support:

- Project-level access controls.
- Role-based permissions.
- Secure authentication.
- Encryption in transit and at rest.
- Audit logging.
- Data isolation between projects.
- Controlled external model access.
- Configurable data retention.
- Explicit user approval for consequential modifications.

External AI providers must not automatically receive confidential project data without appropriate configuration and authorisation.

The system must also protect against malicious instructions embedded in uploaded documents and retrieved external sources.

Analytical outputs should never execute operational changes in external systems without explicit authorisation.

# 15. Key Architectural Decision

The most important distinction in Scenario is the separation between the language model and the analytical state.

The language model interprets questions, develops hypotheses and communicates findings.

The Scenario Engine maintains the structured representation of the project and evaluates how changes affect its analytical state.

The model can propose a new scenario.

The engine validates and records it.

The model can suggest a consequence.

The engine maintains its relationship to the underlying variables, assumptions and evidence.

This separation is fundamental to reproducibility, reliability and future scalability.

# 16. Initial Development Priority

The first development objective is not to build a complete AI platform.

It is to prove that the following process works reliably:

**Project → Structured Model → Assumptions → Variables → Dependencies → Scenario → User Question → Variable Change → Recalculation → New Scenario → Comparison**

If this process works, Scenario has established its central technical capability.

Everything else can be developed on top of it.

---

**END OF TECHNICAL SPECIFICATION**

**Scenario — Anticipatory Intelligence & Scenario Simulation**

Founder: Björn Wikström  
Version: 0.1  
Date: 2026-12-08