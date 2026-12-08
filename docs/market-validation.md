# Scenario Market Validation

## Purpose

Validate whether a specific group has an urgent problem with exploring and reviewing
the consequences of project assumptions, and whether Scenario's structured, traceable
scenario branches would improve the group's current workflow.

This is a research guide, not evidence that the market need or product positioning has
already been validated.

For participant-facing interview questions, see the
[Swedish questionnaire](interview-questionnaire-sv.md) or
[English questionnaire](interview-questionnaire-en.md). General, non-identifying input
can be shared in [GitHub Discussions](https://github.com/wikstrom-bjorn/scenario/discussions/categories/general).
Keep specific interview answers and identifying notes private; do not add them to the
public repository.

## Initial customer hypothesis

Start with this provisional segment because it matches the Core MVP example:

> Teams in public-sector organisations responsible for assessing or implementing
> AI-supported decision systems.

This is a testable starting point, not a committed market choice. Keep interviews
within one segment where possible; do not combine unrelated sectors into one conclusion.

## Research questions

1. What decision or project triggers scenario and consequence analysis?
2. Who performs the analysis, who uses it, and who approves or funds it?
3. What process, tools and external expertise are used today?
4. Where does the current process fail, take too long or lose important context?
5. How are assumptions, evidence, uncertainty and changes recorded?
6. How do teams assess indirect or cascading consequences?
7. What security, privacy, audit and procurement requirements apply?
8. What would make a new tool unacceptable or too risky to adopt?
9. Which existing tool or service would Scenario need to replace, complement or integrate with?
10. What evidence would convince the organisation to pilot and pay for a solution?

## Interview guide

Target 30-45 minutes. Ask about past behaviour and concrete examples. Do not start by
presenting the product idea or asking whether the participant "likes" it.

### Context

- Tell me about the most recent project where your team assessed possible risks or
  future consequences.
- What decision were you trying to make, and what triggered the assessment?
- What was your role? Who else contributed, approved or relied on the findings?

### Current workflow

- Walk me through how the assessment was done, from initial information to final
  decision.
- What documents, tools, methods, consultants or internal teams were involved?
- How were assumptions and evidence recorded?
- How did you handle a change in an assumption after the analysis was complete?
- Can you recall an indirect consequence or dependency that was missed or discovered
  late? What happened?
- Which part consumed the most time or required the most specialist effort?

### Impact and alternatives

- What did the analysis enable the team to do differently?
- What was the cost of the process, in time, money or delayed decisions?
- What happens when the analysis is incomplete or cannot be reproduced?
- What other tools or services have you tried? Why were they kept, changed or rejected?
- Is there an existing budget or procurement route for this work?

### Validation stimulus (use only after the open questions)

Briefly describe a proposed workflow: create a structured project model, preserve a
baseline, change an assumption in a separate branch, trace affected dependencies,
compare branches and reproduce the change history. Explain that AI may assist but that
the analytical state remains structured and reviewable.

- Which part, if any, would fit your actual workflow?
- Which part would not be useful or would create extra work?
- What would need to be visible for you to trust a dependency or conclusion?
- What security, evidence, audit or approval controls would be mandatory?
- What would be a realistic project to test this on?
- Who else would need to approve a pilot?

Do not treat positive reactions to the description as demand evidence. Prioritise
specific examples, current workarounds, budget ownership and willingness to arrange a
pilot.

## Interview record

Create one record per participant. Do not include confidential project details or
personal data unless the participant has agreed to its collection and storage.

| Field | Notes |
|---|---|
| Participant role and organisation type | |
| Segment fit | |
| Recent project example | |
| Current process and tools | |
| Pain point and frequency | |
| Consequence of the pain | |
| Existing alternatives | |
| Buyer, budget and approval path | |
| Security or regulatory requirements | |
| Evidence of willingness to pilot | |
| Disconfirming evidence | |
| Follow-up / introduction offered | |

Separate direct quotes or observed facts from interviewer interpretation. Record
disconfirming evidence with the same care as supporting evidence.

## Competitive and substitute landscape

Investigate actual products and workflows in these categories. Do not assume every
category is a direct competitor; classify each alternative by the job it performs for
the target user.

| Alternative category | Questions to answer |
|---|---|
| Risk and GRC platforms | Do they model dependencies and scenario branches, or primarily register risks and controls? |
| Strategic foresight tools and consultancies | How are scenarios produced, updated, evidenced and operationalised? |
| Project/programme risk tools | How do they represent assumptions, impacts, ownership and changes? |
| Business continuity and resilience tools | What scenarios and recovery dependencies can users model? |
| System dynamics, digital twins and modelling tools | What causal structures can users build, and what expertise is required? |
| General-purpose AI and research assistants | Can outputs be traced to evidence and maintained as versioned structured state? |
| Internal spreadsheets, documents and workshops | What keeps users with the current workflow, and what are its limitations? |

For each named alternative, capture the product name, vendor, source URL, date checked,
target customer, job performed, relevant capabilities, deployment/security posture,
pricing or procurement evidence, observed limitations and confidence in each finding.
Prefer official product documentation for capability claims and label unverified
assumptions explicitly.

## Synthesis and decision gate

After at least five interviews within the chosen segment:

1. Summarise repeated pains and counterexamples.
2. Identify the current substitute and the buyer separately from the end user.
3. Compare evidence across interviews; do not count repeated opinions as independent
   proof when participants share the same organisation or process.
4. Update the competitor matrix using sourced, dated claims.
5. Decide whether to proceed, narrow the segment, change the problem, or pause.

Proceed to a pilot only if participants can describe a recent, consequential workflow
problem, existing alternatives leave a meaningful gap, and at least one organisation
offers a realistic project and path to a pilot. Five interviews are an initial
qualitative signal, not statistically representative market validation.
