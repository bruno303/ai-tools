---
name: rfc-implementation-plan
description: Use when an approved or mostly-final RFC must become an implementation-ready plan grounded in repository evidence, with sized tasks, dependencies, validation, and only material clarification questions.
---

# RFC Implementation Plan

## When to use

Use this skill when an RFC is approved or mostly final and its decisions need
to be translated into an implementation-ready plan. It is a bridge between a
design decision and the execution workflow.

Do not use it to draft, redesign, or approve an RFC; to make a general plan
when no RFC exists; or to execute an already-written plan. This skill stops
after producing the plan. The plan should work with the harness's normal
implementation flow and remain compatible with `subagent-plan-execution` when
that heavier workflow is explicitly invoked.

## Evidence and RFC extraction

Inspect the RFC first and extract, without reopening settled design choices:

- goals and non-goals;
- constraints and explicit decisions;
- the selected design and affected interfaces;
- compatibility, migration, rollout, and operational requirements; and
- implementation-relevant acceptance criteria.

Resolve evidence in this order:

1. explicit RFC decisions and constraints;
2. repository guidance and contracts (`AGENTS.md`, `CLAUDE.md`, schemas, and
   documented workflows);
3. current code and tests;
4. nearby patterns; and
5. low-risk inference.

Record conflicts rather than silently choosing between strong sources.

Carry the extracted constraints, non-goals, behavior-affecting defaults, and
their acceptance evidence into the plan's constraints section so execution
briefs can preserve them.

## Repository inspection

Inspect the affected modules and their boundaries before sizing work. Include,
as applicable, abstractions and implementations, integration points and
callers, related tests, configuration, migrations and persistence,
infrastructure, deployment/rollout, and observability or other operational
concerns. Follow existing dependency direction and patterns. The plan should
name repository areas, not merely list guessed files.

For unfamiliar or non-trivial reconnaissance, use `analyze-codebase`; keep
direct reads preferred for small, already-localized checks. Shared
reconnaissance may use that skill's optional delegation, but this workflow
remains planning-only and does not orchestrate implementation workers.

Classify each finding as one of:

- **RFC-settled** — decided by the RFC;
- **repository-derived detail** — established by code, tests, contracts, or
  project conventions;
- **RFC/repository contradiction** — strong evidence disagrees; or
- **missing implementation-critical decision** — inspection cannot safely
  determine an outcome that materially affects implementation.

Inspect before asking. Infer safe, low-risk details and state important
assumptions briefly. Batch only material clarification questions, prioritizing
behavior, public contracts, persistence, compatibility/rollout, and failure
semantics. Do not ask for confirmation of established conventions.

## Task decomposition and dependencies

Group work by cohesive outcome rather than by file. Keep a small RFC as one
task. Split only when there is a real dependency boundary, independent
ownership, materially different risk, or meaningful validation boundary. Avoid
file-level microtasks. A cohesive outcome that exceeds the size rule (at most
~3 production files, one focused verify command) is split along its validation
boundary.

Record dependencies explicitly. Default to serial execution. Mark tasks
parallel-safe only when there is no dependency path and no conflicting
repository scope. Worktrees and dispatch are execution concerns, not
responsibilities of this skill.

Every task must have the mandatory fields shown in the Output template:
objective, repository area, files, signatures, test first, imitate,
requirements, out of scope, dependencies, and validation. Paths confirmed by
repository inspection are listed exactly; unconfirmed ones are written
`TBD (resolve during execution prep)` instead of guessed. Add the ambiguity
check: if a fast implementer could reasonably build the task two different
ways, add the missing decision (signature, data shape, error behaviour,
placement) before finishing the plan.

If `subagent-plan-execution` is explicitly invoked later, its existing
pre-dispatch normalization step owns the exact writable path allowlist and may
resolve clearly necessary supporting paths from this plan. That is execution
preparation, not another design/planning pass.

Include final integration validation for the complete change.

## Output

Produce a concise, writable plan with this shape:

```markdown
# Implementation plan: <RFC>

## Implementation summary
- <selected behavior and important RFC decisions>

## Affected areas
- <modules, boundaries, configuration, data, infrastructure, operations>

## Assumptions and blockers
- <repository-derived assumptions>
- <material blockers or “none”>

## Constraints, non-goals, and acceptance evidence
- <RFC constraint, non-goal, or default that affects behavior, with the evidence that shows it is met>

## Ordered tasks
### Task 1: <cohesive outcome>
- **Objective:** <observable result>
- **Repository area:** <paths/modules and boundaries>
- **Files:** <confirmed paths with `(created|modified|deleted|renamed)`, or `TBD (resolve during execution prep)`>
- **Signatures:** <full signature of every new or changed public symbol, or `none`>
- **Test first:** <test name, file, and what it asserts (input -> expected output)>
- **Imitate:** <one neighbouring file path and the pattern to copy>
- **Requirements (expected behaviour):** <numbered, each testable>
- **Out of scope:** <things not to do or touch>
- **Dependencies:** <none or task IDs>
- **Validation:** <exact verify command and acceptance criteria>

## Execution notes
- <serial/parallel rationale and constraints for the execution workflow>

## Final integration and validation
- <cross-task checks, rollout/migration checks, and final test command>
```

Filled task example:

```markdown
### Task 1: Reject long usernames
- **Objective:** `validate_username` raises `ValueError` for names longer than 32 characters.
- **Repository area:** `src/users/` validation, tests in `tests/users/`.
- **Files:** `src/users/validation.py` (modified), `tests/users/test_validation.py` (modified)
- **Signatures:** `def validate_username(name: str) -> None`, raises `ValueError`.
- **Test first:** `test_validate_username_rejects_33_chars` asserts `validate_username("a" * 33)` raises `ValueError`.
- **Imitate:** `src/users/email_validation.py`, same raise-`ValueError` style.
- **Requirements (expected behaviour):** 1. 32 characters accepted. 2. 33 characters rejected.
- **Out of scope:** API error mapping; DB column length.
- **Dependencies:** none
- **Validation:** `pytest tests/users/test_validation.py -q` passes, including the new test.
```

The plan must contain enough concrete repository scope and acceptance-oriented
validation to start implementation without another design pass. Exact worker
allowlists, worktrees, and dispatch details remain execution concerns. See
[references/examples.md](references/examples.md).

## Boundaries

This skill only inspects, resolves material ambiguity, and writes the plan. It
must not implement code, run tests or other verification, perform code review,
manage worktrees, or orchestrate implementation-worker dispatch. Shared
repository reconnaissance may still follow `analyze-codebase` when needed.
