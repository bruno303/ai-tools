# Review Dimensions

## Correctness

Check whether the implementation performs the intended behavior correctly.

Look for:

- incorrect logic
- invalid assumptions
- missing cases
- invalid state transitions
- wrong return values
- incorrect conditionals
- incorrect data transformations
- broken error propagation
- incorrect API behavior
- inconsistent behavior between related code paths
- races or concurrency bugs
- regression risks
- behavior that contradicts tests, contracts, or requirements

Prioritize problems that can cause incorrect runtime behavior.

Before reporting a regression, verify the baseline behavior. Confirm that the
pre-change code did not already behave that way, and identify how the change
introduces or exposes the problem. Do not label unchanged pre-existing behavior
as introduced by the change without that evidence.

## Reliability

Evaluate behavior under realistic failure conditions.

Consider, when relevant:

- retries
- timeouts
- partial failures
- concurrency
- idempotency
- transaction boundaries
- resource cleanup
- network failures
- database failures
- duplicate requests or events
- malformed input
- missing data
- external service failures
- error propagation
- graceful degradation
- cancellation
- ordering guarantees
- consistency between writes and side effects

Do not invent extremely hypothetical failure modes that are not meaningful for
the application.

## Readability and Maintainability

The implementation should be easy for an engineer familiar with the project to
understand.

Check for:

- unclear naming
- unnecessary complexity
- deeply nested logic
- hidden side effects
- confusing control flow
- duplicated logic
- mixed responsibilities
- abstractions that obscure rather than simplify behavior
- functions, methods, or classes doing too many unrelated things
- code whose intent cannot be understood without excessive context
- unnecessary indirection
- inconsistent terminology for the same domain concept

Prefer simple, explicit, project-consistent solutions.

Do not recommend abstractions merely for the sake of abstraction.

Do not report subjective style preferences unless they materially affect
readability or violate an established project convention.

## Structural Design

Check whether abstractions and patterns are justified by a concrete problem and
whether existing project patterns were reused.

When a change adds or changes a boundary, abstraction, wrapper, event flow,
persistence layer, or dependency wiring, apply the `software-design` skill's
`references/review-checklist.md`.

Focus on:

- abstractions that protect no real boundary or remove no meaningful duplication
- hidden globals, singletons, or service-locator behavior
- dependency direction and ownership of interfaces
- repositories or units of work that leak persistence details or exist without a
  real transaction boundary
- events or observers creating hidden control flow where a direct call would be
  clearer
- pattern misuse or inconsistent application compared with the project
- test coverage at the new seam

Treat SOLID as a diagnostic for concrete risks, not a checklist. Do not flag a
design merely because another pattern is possible or because a principle could
be read as violated in the abstract.

## Feature Coherence

Review the feature as a whole.

Determine whether:

- all components agree on the intended behavior
- API, domain, persistence, integrations, and tests describe the same behavior
- different parts of the change make conflicting assumptions
- one code path contradicts another
- validation agrees with downstream requirements
- naming matches actual behavior
- persistence semantics agree with business logic
- the feature creates impossible or contradictory states
- the implementation works end-to-end

Explicitly look for conflicts such as:

- one component treating a value as optional while another requires it
- validation accepting a state downstream code cannot process
- an API contract promising behavior the domain layer does not implement
- persistence semantics conflicting with domain rules
- tests encoding behavior different from the implementation
- two execution paths implementing the same feature differently

When reporting a conflict, identify both sides and explain why they cannot both
be correct.

## Project Consistency

Compare the implementation with the project's established patterns.

Check whether it respects:

- architecture
- module boundaries
- package and directory organization
- dependency direction
- naming conventions
- error handling
- logging
- observability
- testing patterns
- configuration patterns
- persistence patterns
- domain modeling conventions
- integration conventions

Flag inconsistencies when they:

- violate explicit repository rules
- break architectural boundaries
- introduce a materially different pattern without justification
- increase maintenance cost
- make similar code behave inconsistently
- create unnecessary conceptual duplication

When reporting such an issue, reference the relevant `AGENTS.md` or `CLAUDE.md` guidance or
existing project pattern that establishes the expected approach.

## Tests

Evaluate whether tests adequately protect the introduced behavior.

Look for:

- important behavior without coverage
- missing failure scenarios
- missing boundary conditions
- missing regression tests for fixed bugs
- tests that only assert implementation details
- tests too weak to catch realistic regressions
- tests contradicting the intended feature behavior
- tests inconsistent with project conventions
- happy-path-only coverage where failure handling is part of the feature

Do not request tests for trivial implementation details that add little value.
