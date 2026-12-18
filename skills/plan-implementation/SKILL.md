---
name: plan-implementation
description: Use when a task needs a concrete implementation plan with file changes, technical decisions, risks, and test strategy before coding.
---

# When to use
Use for:
- medium or large tasks
- changes crossing multiple layers or modules
- tasks with unclear technical decisions or risk

Do not use for:
- tiny self-evident edits
- pure review tasks after code is already written

# Goal
Produce a concrete implementation plan with no silent assumptions.

# Clarification rule
Do not make assumptions about missing technical details that materially affect implementation.
Ask the user targeted questions before finalizing the plan whenever important details are missing.

Examples of details to clarify when relevant:
- API request and response shape
- authentication and authorization behavior
- validation rules
- idempotency requirements
- concurrency or race-condition constraints
- transaction boundaries
- retry and timeout expectations
- migrations and backward compatibility
- observability requirements
- rollout and failure handling

# Process
1. Restate the goal, confirmed requirements, constraints, non-goals, and
   important decisions.
2. Identify missing details that block a reliable plan.
3. Ask the user targeted questions for those gaps.
4. Propose the smallest viable design consistent with the repository, recording
   the pattern decision defined below. Use the `software-design` skill to name
   the concrete force and compare candidate patterns when one is warranted.
5. List file-by-file changes.
6. Define test strategy, acceptance evidence, risks, and rollout concerns.

# Pattern decision gate

Record a pattern only when a force exists. When none does, write `none` — an
explicit `none` is a valid and frequent answer.

```text
Pattern decision:
- force: <the concrete pressure this design must absorb>
- response: <pattern or plain structure> + why it is the cheapest answer
- cost / rejected: <what it adds> · <simpler option and why it is insufficient>
```

A force is concrete when it names what breaks without the pattern. Examples:

- two implementations must be selected at runtime;
- I/O crosses a boundary and must be substitutable in tests;
- a dependency must point inward so the domain stays free of transport concerns;
- a concern must apply across call sites without editing each one.

These are not forces: "so it can be extended later", "for separation of
concerns", "cleaner", "more scalable". They select nothing.

- No named force, no pattern.
- At most two patterns. Beyond that the design is too large — split it instead
  of adding structure.
- A pattern the repository does not already use is a deviation. Record it as a
  deviation with the reason; never introduce it silently.
- `cost / rejected` is mandatory. Without it the entry is a preference, not a
  decision.
- If an approved RFC or design document already settles the pattern decision,
  reference it instead of restating it.

Use the `software-design` skill's `references/pattern-selection.md` when a force
maps to more than one candidate pattern, and `references/patterns.md` for its
tradeoffs and common misuse. The catalog is a reference, not a checklist: the
gate above still decides whether a pattern is warranted.

The recorded decision is a review criterion: `code-review` checks the code
against it, and a silent divergence is a finding.

# Diagrams

Author the component and sequence diagrams here, while planning — not at PR time.
The plan is the authority a reviewer compares the code against.

- Component: modules and dependency direction, 3 to 12 nodes, one edge per real
  dependency, no class diagrams.
- Sequence: one, for the riskiest flow, including the partial-failure branch, so
  ordering, transaction boundaries, and compensation stay visible.
- Validate that each Mermaid block renders before finalizing the plan.
- Skip diagrams only when the change is localized enough that the file list
  already states the structure.

`open-pr` copies these into the PR body; `code-review` compares the code against
them.

# Task fields
When the plan is split into tasks (for example for `subagent-plan-execution`), each task lists these mandatory fields, one line each:

- Task: one-sentence observable outcome
- Files: every path with `(created|modified|deleted|renamed)`
- Signatures: full signature of every new or changed public symbol, or `none`
- Test first: test name, file, and what it asserts (input -> expected output)
- Imitate: one neighbouring file path and the pattern to copy
- Requirements: numbered, each testable
- Constraints and non-goals: relevant to this task
- Out of scope: explicit list of things not to touch
- Verify: the exact focused command
- Dependencies: prior tasks relied on, or `none`

Each task obeys the size rule (at most ~3 production files, one focused verify command; otherwise split it), the ambiguity check (a fast model must not be able to implement it two different ways; add the missing signature, data shape, error behaviour, or placement), and the unknown-path rule (write `TBD (resolve during execution prep)`, never guess a path).

Example:

```text
Task: Reject usernames longer than 32 characters.
Files: src/users/validation.py (modified); tests/users/test_validation.py (modified)
Signatures: def validate_username(name: str) -> None (raises ValueError)
Test first: test_validate_username_rejects_33_chars asserts validate_username("a"*33) raises ValueError
Imitate: src/users/email_validation.py (same raise-ValueError style)
Requirements: 1. 32 chars accepted. 2. 33 chars raises ValueError.
Constraints and non-goals: validation only; no DB change.
Out of scope: API error mapping; DB column length.
Verify: pytest tests/users/test_validation.py -q
Dependencies: none
```

Optional plan keys read by `subagent-plan-execution` (one line each):
- `context-budget: <tokens>` – orchestrator token budget.
- `verify-gate:` – list of build/lint commands the orchestrator runs after each task; `verify-gate: off` disables the gate.
- `review-mode: open | checklist` – task review style; `checklist` for small/fast reviewers.
- `simplify: off` – skip the simplify pass.

# Rules
- Keep the plan grounded in existing repo patterns.
- Separate confirmed requirements from open questions.
- Preserve relevant requirements, constraints, non-goals, and decisions, and
  explain how the intended behavior will be verified.
- Ground file changes in repository inspection, accounting for files created
  by earlier tasks. Resolve material path mismatches rather than guessing.
- Prefer minimal architecture changes.
- Mark the plan as draft if important questions remain unanswered.

# Output
Provide:
- goal and assumptions confirmed by the user
- relevant requirements, constraints, non-goals, and important decisions
- open questions still pending
- proposed design, including the pattern decision or an explicit `none`
- component and sequence diagrams, unless the change is localized enough to skip them
- file-by-file implementation plan grounded in repository inspection, split into tasks with the mandatory task fields when the work has more than one task
- test strategy
- risks, migrations, and rollout notes
