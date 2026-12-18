---
name: code-review
description: >-
  Perform a senior-level code review of a feature or code change, focusing on
  correctness, reliability, readability, maintainability, feature coherence,
  tests, and consistency with the project's architecture, patterns, structure,
  and conventions. Use AGENTS.md or CLAUDE.md and nearby repository code as the project
  baseline. Avoid low-value nitpicks and report only actionable, evidence-backed
  findings.
---

# Code Review

Perform a high-quality code review as an experienced senior software engineer.

The review must evaluate the change in the context of the entire feature and the
existing project, not only as isolated code or a diff.

## Objectives

Determine:

1. What the feature or change is trying to accomplish.
2. Whether the implementation actually accomplishes it.
3. Whether it introduces bugs, edge cases, reliability problems, regressions,
   or invalid behavior.
4. Whether the code is easy for another engineer to understand and maintain.
5. Whether all parts of the feature agree on the same behavior.
6. Whether the change follows the project's architecture, patterns, structure,
   and conventions.
7. Whether tests adequately protect the intended behavior.

Prioritize meaningful engineering problems over stylistic preferences.

---

# Depth

Pick one. The default is `standard`.

- **quick**: single pass over the diff and its direct callers. Skip the
  subagent verifier. Still apply the evidence rules in step 4.
- **standard**: the workflow below, with the single optional verifier.
- **deep**: parallel finders and a three-verifier vote per finding, as described
  in `references/deep-mode.md`. Use it where one missed bug costs more than the
  extra review time.

This skill works best when the reviewer is at least as strong as the author
model. For task-level gates run by a small/fast reviewer, `subagent-plan-execution`
uses a fixed checklist instead; keep the full review for the final aggregate
review.

The user can request a depth, or `REVIEW.md` can set it with a `Depth:` line. An
explicit user request wins.

---

# Review Workflow

## 1. Understand the Change

Before judging the implementation:

- Identify the purpose of the feature.
- Identify the user-visible, domain, API, persistence, integration, or internal
  behavior being changed.
- Inspect the changed files.
- Inspect enough surrounding code to understand how the feature fits into the
  existing system.
- Inspect callers, dependencies, interfaces, domain models, and tests when they
  materially affect the behavior.

Do not assume requirements that are unsupported by the repository context.

If the intended behavior is ambiguous, infer it from the strongest available
evidence in this order:

1. Explicit requirements or task description.
2. Tests.
3. Public interfaces and API contracts.
4. Domain models and invariants.
5. Existing project behavior and patterns.
6. Relevant documentation.

If two sources conflict, report the conflict instead of silently choosing one.

## 2. Read Project Guidance

Read the project's `AGENTS.md` or `CLAUDE.md`.

If both exist, read both and combine the relevant guidance. If they conflict, prefer the more specific instruction for the affected area and explicitly note any unresolved conflict.

Extract only the parts relevant to the code being reviewed.

Focus on:

- architecture
- module boundaries
- directory and package structure
- dependency direction
- naming conventions
- error-handling conventions
- testing conventions
- logging and observability
- configuration patterns
- persistence patterns
- domain modeling
- integration patterns
- repository-specific rules

Do not repeat or load unrelated guidance into the review.

Treat explicit repository rules as stronger evidence than generic industry best
practices.

### Read REVIEW.md, when it exists

Look for `REVIEW.md` at the repository root only; skip it silently when absent. It narrows or extends what you report and never relaxes the verification rules.

Load references/project-artifacts.md when `REVIEW.md` exists.

## 3. Inspect Existing Patterns

When relevant, find similar code already present in the project.

Use existing implementations to understand:

- how similar features are structured
- where responsibilities normally live
- how dependencies are introduced
- how errors are represented and propagated
- how transactions are handled
- how integrations are wrapped
- how tests are organized
- how domain behavior is modeled

Prefer established project patterns unless the new implementation has a clear,
defensible reason to differ.

Do not flag a difference merely because another design is possible.

### Compare against recorded design artifacts, when they exist

Use a recorded plan, RFC, or PR description as evidence for pattern and diagram decisions. Report divergence only when the code is wrong or the artifact is stale.

Load references/project-artifacts.md when a recorded plan, RFC, ADR, or PR description exists.

## 4. Verify Findings

Before writing the report, run a falsification pass over every candidate finding.
Do not trust a claim because it reads plausibly; try to disprove it.

For each candidate, record:

- **Evidence**: the exact line, quote, or command output that supports the claim.
- **Failure path**: a concrete trigger and the consequence in the current code.
  If you cannot name a trigger, the item is an observation, not a finding.
- **Scope**: whether the problem exists in the current code, or only if the code
  or protocol changes later.
- **Check**: the cheapest test, `grep`, type check, or call-path inspection that
  could disprove the claim, and its result.

For a finding that rests on a project rule or convention (`AGENTS.md`,
`CLAUDE.md`, an established pattern), also confirm the code is actually in
violation:

- Quote the rule and the exact line that breaks it.
- Read the rule's intent, not only its wording. If the code achieves what the
  rule protects, it is not a violation.
- Check the rule's stated exceptions and any "prefer"/"avoid" softening. A rule
  that says "avoid X" is not broken by every X.
- Check whether nearby code already complies in substance, with the situation the
  rule targets handled in a different but equivalent form.
- Apply the rule with judgment. When complying would be clearly more complex than
  the deviation, drop the finding or report it as an observation.

If you cannot quote both the rule and the breaking line, it is not a finding.

Assign an evidence grade:

- **Reproduced**: a command or test demonstrates the failure.
- **Inspected**: the code path and contract prove the failure; no runnable
  reproduction exists.
- **Speculative**: plausible, but no concrete trigger in the current code.

Only `Reproduced` and `Inspected` items may be reported as findings.
`Speculative` items are observations at most; drop them unless the reader needs
the future risk.

In `deep` mode, replace the single verifier below with the parallel finders and
three-verifier vote in `references/deep-mode.md`.

When the harness supports subagents and the review is large (three or more
findings) or touches a high-risk area (authentication, authorization, payments,
persistence, protocol or wire compatibility), dispatch a fresh verifier with only
the diff and the findings list. The verifier must reproduce each `Reproduced`
claim or mark it `NEEDS-RECHECK`, and re-derive each `Inspected` claim from the
code. Do not give the verifier the original reasoning. Treat a `NEEDS-RECHECK`
result as unverified: demote the item to an observation or drop it.

---

# Review Dimensions

Before inspecting the diff, check every dimension:

- **Correctness**: intended behavior, logic, state, error propagation, races, regressions.
- **Reliability**: failure conditions, retries, timeouts, partial failures, idempotency, cancellation.
- **Readability and Maintainability**: naming, complexity, hidden side effects, duplication, indirection.
- **Structural Design**: justified abstractions, dependency direction, hidden globals, persistence leaks.
- **Feature Coherence**: all parts agree on behavior; no conflicting assumptions across layers.
- **Project Consistency**: architecture, conventions, and established patterns, with AGENTS.md or CLAUDE.md cited.
- **Tests**: coverage of introduced behavior, failure paths, boundaries, and fixed-bug regressions.

Load references/review-dimensions.md before inspecting the diff.

---

# Low-Value Comment Filter

Report a finding only if you can cite `file:line`, quote the code, and state
a concrete failing scenario (input or state -> wrong outcome). Otherwise it is
an observation or nothing.

Do not produce comments merely because:

- the code could be written differently
- another abstraction might be more elegant
- a naming choice is slightly subjective
- formatting could be different
- a micro-optimization exists
- an extremely hypothetical edge case exists
- a different design is personally preferable
- a generic best practice differs from the project's established convention

Before reporting a finding, ask:

> What realistic problem does this cause?

If there is no meaningful answer, do not report it. If the consequence only
exists after a future change to the code or protocol, record it as an observation
instead of a finding. A latent risk is useful context, but it is not a defect in
the change under review.

Every finding must be:

- concrete
- actionable
- supported by evidence
- relevant to correctness, reliability, maintainability, coherence, tests, or
  project consistency

Do not manufacture findings to make the review appear thorough.

A clean review is a valid result.

---

# Severity

Use the following severity levels.

## Critical

Use when the issue is likely to cause:

- data loss
- serious security vulnerability
- severe production failure
- unrecoverable corruption
- a fundamentally broken feature

## High

Use for:

- significant correctness bugs
- substantial reliability issues
- likely regressions
- broken core behavior
- serious architectural violations
- failures affecting common or important execution paths

## Medium

Use for:

- meaningful edge-case bugs
- maintainability problems with concrete future cost
- inconsistencies with project patterns
- incomplete failure handling
- test gaps around important behavior
- feature contradictions with limited immediate impact

## Low

Use only for legitimate, limited-impact improvements that still have a concrete
engineering benefit.

Do not inflate severity.

---

# Output

Findings use the fixed finding format.

The review ends with the fixed final output sections.

Load references/report-format.md before writing findings or the final review.

---

# Re-reviews

Apply when reviewing a change that was already reviewed and then updated. Review only the new diff and the code it affects, and do not repeat open findings.

Load references/re-reviews.md when reviewing a change you or another reviewer already reviewed.

---

# Review Principles

Always follow these principles:

- Review behavior before style.
- Prefer correctness over elegance.
- Prefer reliability over cleverness.
- Prefer readability over unnecessary abstraction.
- Prefer existing project conventions over generic best practices.
- Evaluate the feature end-to-end.
- Look for contradictions between different parts of the implementation.
- Distinguish actual defects from optional improvements.
- Do not assume missing requirements without repository evidence.
- Do not review only the diff when surrounding context is needed.
- Do not make speculative claims without evidence.
- Do not generate findings just to appear thorough.
- Prefer a smaller, verified report over a larger, plausible one.
- A finding without a concrete failure path is an observation, not a finding.
- Do not use a confidence number as a substitute for evidence.
- Every reported issue must be defensible to the engineer who wrote the code.
- When uncertain whether something is a defect or merely a preference, omit it
  unless repository evidence makes the issue concrete.
