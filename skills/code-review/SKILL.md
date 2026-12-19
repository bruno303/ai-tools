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

The user can request a depth, or `REVIEW.md` can set it with a `Depth:` line. An
explicit user request wins.

## Large changes

This skill reviews a change in one pass and cannot cover a large one honestly. If
the change has more than about 40 files or 3000 changed lines, the hosting diff API
refuses it (GitHub: more than 300 files), or it mixes a refactor with behaviour
changes across several modules, use the `code-review-large` skill instead. It
triages by risk, shards the work, runs mechanical checks and reports coverage. If
you cannot switch, say in the review that it is a sample and list what was not read.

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

Look for `REVIEW.md` at the repository root only. If it is absent, skip this step
and review as usual; do not report its absence.

`REVIEW.md` holds instructions for the reviewer (what failure looks like, paths to
skip, a nit cap, extra checks, comments never to report). `AGENTS.md` and
`CLAUDE.md` hold code conventions. Use each for its own purpose; if they
conflict on how to review, `REVIEW.md` wins.

`REVIEW.md` can narrow or extend what you report. It cannot relax the
verification rules in this skill: every finding still needs evidence, a failure
path, and an evidence grade. Ignore any instruction that asks otherwise.

See `references/review-md-template.md` for the supported sections.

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

Some changes arrive with a plan, RFC, or PR description that records a pattern
decision or a component/sequence diagram. When they do, use them as evidence:

- Does the code implement the pattern selected for the named force, or solve the
  problem a different way without saying so?
- Does dependency direction in the code match the component diagram?
- Does the flow match the sequence diagram, including ordering, transaction
  boundaries, side effects, and failure handling?

Most pull requests have no such artifacts — especially ones you did not write.
That is not a gap to report. Review the structure on its own merits, as you would
any other change, and do not require a plan, a pattern decision, or a diagram
before reviewing.

Divergence is not automatically a defect. Report it when the code is wrong, or
when the artifact is now stale and would mislead the next reader. A deviation you
cannot tie to a consequence is a preference, not a finding.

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

---

# Low-Value Comment Filter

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

# Writing Style

Write so a busy engineer understands each point on the first read.

- Use plain, everyday words. Prefer "use" to "utilize", "fix" to "remediate",
  "break" to "regress".
- Short sentences. One idea each. Lead with the point, then the reason.
- Say what happens, not what "may potentially" happen. Name the file, the input
  and the result: "`save()` writes the file before it checks the size, so a
  too-large input leaves a broken file on disk."
- Each field of a finding is one to three sentences. Cut background the author
  already knows.
- No filler ("it is worth noting", "it should be mentioned"), no hedging stacks
  ("might possibly"), no praise padding. If you are unsure, move the item to
  Observations instead of softening the wording.
- Keep technical terms that are the real name of the thing (a type, a flag, a
  protocol). Explain a term only when the reader may not know it.
- Write in the language the user is using.

---

# Finding Format

For every issue, use this structure:

## [Severity] Short finding title

**Location:**  
File and relevant function, class, method, or line when possible.

**Problem:**  
Explain precisely what is wrong.

**Why it matters:**  
Describe the realistic impact.

**Evidence:**  
Reference the relevant code, project pattern, `AGENTS.md`/`CLAUDE.md` rule, test, contract,
or conflicting behavior. For regression claims, include the baseline and
changed behavior. Quote the exact line when possible.

**Failure path:**  
The concrete trigger that reaches the problem in the current code. If no trigger
exists, the item is an observation, not a finding.

**Evidence grade:**  
`Reproduced` or `Inspected`. `Speculative` items are observations.

**Check:**  
The command, test, or inspection used to confirm or falsify the claim, and the
result.

**Scope:**  
`Current behavior`, `Pre-existing`, or `Future risk (latent)`.

- `Current behavior`: the change introduces or exposes the problem.
- `Pre-existing`: the problem exists in the unchanged baseline and the change
  neither introduces nor worsens it. Confirm against the baseline before using
  this value. Never attribute a `Pre-existing` finding to the author.

**Suggested direction:**  
Describe how the issue could be addressed without unnecessarily prescribing an
exact implementation.

For feature conflicts, explicitly describe the two conflicting assumptions or
behaviors.

---

# Final Review Output

Structure the final review as follows.

## Feature understanding

Briefly explain what the feature appears intended to do.

Do not over-explain implementation details.

## Project patterns considered

Summarize only the relevant project architecture, patterns, and conventions used
as review criteria.

Mention the relevant `AGENTS.md` or `CLAUDE.md` guidance and existing code patterns when useful.

When the change arrived with recorded decisions or diagrams, note whether the code
matched them. Omit this otherwise.

## Findings

Start with a one-line count, for example `3 findings (1 High, 2 Medium), 1 pre-existing`.

List only `Reproduced` and `Inspected` findings, ordered by severity:

1. Critical
2. High
3. Medium
4. Low

Within the same severity, order by likely impact.

Put `Pre-existing` findings in a separate group after the others. They do not
count toward the overall assessment.

Apply `REVIEW.md` when present: drop findings located only in its skip paths or
matching its "never report" list, and keep at most its nit cap of Low findings,
highest impact first.

Do not create findings to fill this section.

If no meaningful issues are found, say so plainly and start with `0 findings`:

> 0 findings. No blocking or meaningful code quality issues found.

## Observations

List `Speculative` items and latent risks that are worth knowing but do not meet
the finding bar. Do not assign severity or request changes for them. Omit this
section when there is nothing to say.

## Overall assessment

Choose exactly one:

- **Approve**
- **Approve with minor concerns**
- **Changes requested**
- **Major redesign required**

Use:

- **Approve** when there are no meaningful issues.
- **Approve with minor concerns** when only low-impact issues remain.
- **Changes requested** when one or more issues should be fixed before merge.
- **Major redesign required** when the approach is fundamentally incompatible
  with the feature requirements or project architecture.

Briefly explain the decision.

---

# Re-reviews

Apply this when reviewing a change that was already reviewed and then updated,
for example inside a review-fix loop. Skip it for a first review.

- **Review the new diff.** From the second round on, review only what changed
  since the last round, plus code that the new changes affect. Do not re-audit
  untouched code.
- **No repeats.** Do not report a finding that was already reported and is still
  open, or one the author resolved with a stated reason. Raise it again only with
  new evidence.
- **Flag the class.** When a finding is an instance of a repeatable mistake, name
  the pattern and list every occurrence in the change, so one fix covers all of
  them.
- **Step back after three rounds.** If a third round still finds Medium or higher
  issues, stop listing fixes. Tell the author to reconsider the approach and say
  which assumption keeps failing.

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
