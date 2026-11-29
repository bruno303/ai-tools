---
name: prepare-pr-review
description: >-
  Prepare a focused human review guide for a pull request or completed code
  change. Use when implementation has already been reviewed or verified and a
  human needs to know where to spend attention. Map risk, critical flows,
  important decisions, reading order, and reviewer questions without duplicating
  a full code review or issuing an approval decision.
---

# Prepare PR Review

Turn a large pull request into a concise map of where human review attention is
most valuable.

This skill is not another code reviewer. It should help a reviewer inspect the
important decisions and execution paths without reading every changed line with
equal depth.

## Goal

Answer:

> Where should a human reviewer spend attention, and what should they verify?

## Use When

Use this skill when:

- a PR or completed change is ready for human review;
- the change is too large to read every line with equal attention;
- normal code review, tests, static analysis, or other verification have already
  covered general correctness and quality;
- the reviewer wants a prioritized reading guide rather than another findings
  report.

Do not use it as a replacement for `code-review`, tests, static analysis, or a
specialized security review.

## Boundary

Do not perform a second full code review.

Do not:

- issue Approve / Request changes decisions;
- exhaustively inspect every changed line;
- repeat style, lint, naming, or generic maintainability comments;
- manufacture findings to appear thorough;
- treat passing checks as proof of semantic correctness;
- claim that low-risk code is guaranteed correct.

If an obvious serious defect appears while preparing the guide, mention it
briefly as a blocking observation, then continue producing the review guide.

## Evidence

Use the strongest available evidence:

1. Task, issue, PR description, RFC, or implementation plan.
2. Changed files and diff.
3. Relevant `AGENTS.md`, `CLAUDE.md`, and repository guidance.
4. Relevant tests and public contracts.
5. Surrounding code needed to understand changed execution paths.
6. Analogous existing code when it clarifies intent or risk.

Inspect only enough repository context to understand the change.

## Repository reconnaissance

Use focused repository reconnaissance only when the diff is not enough to
understand the changed behavior and its surrounding execution paths.

Treat reconnaissance as trivial when the changed area is already localized and
the relevant callers, dependencies, contracts, and surrounding patterns can be
understood with a few targeted reads.

For non-trivial reconnaissance, dispatch a fresh named `codebase-reader` when
that profile is supported. Typical triggers include:

- changes spanning multiple modules or architectural boundaries;
- unfamiliar code areas;
- persistence, transactions, concurrency, retries, or idempotency;
- external integrations or public contracts;
- changes whose risk depends on callers or downstream behavior not visible in
  the diff.

Give the reader a narrow task based on the PR, for example:

> Given this change and its intended behavior, map only the surrounding code
> needed to understand the changed execution paths. Identify relevant callers,
> dependencies, architectural boundaries, analogous implementations, and
> invariants that are not obvious from the diff. Report evidence and uncertainty.
> Do not review the implementation, produce findings, assign risk, or issue an
> approval decision.

The reader should return concise evidence covering:

- relevant files and symbols outside the diff;
- callers and downstream dependencies;
- boundary crossings and execution flow;
- established patterns that affect interpretation;
- invariants, contracts, or assumptions implied by surrounding code;
- unresolved contradictions or missing context.

The parent session remains responsible for interpreting that evidence, assigning
review attention, selecting critical flows, and producing the final review
brief.

If the `codebase-reader` profile cannot be resolved or delegation is
unavailable, perform the same focused reconnaissance in the parent session.
Never hard-code a model in this skill.

## Process

### 1. Establish expected behavior

Briefly identify:

- what the change is intended to accomplish;
- important behavior that changes;
- invariants or guarantees that matter to review;
- meaningful failure behavior.

Do not restate the whole task.

### 2. Group the change by responsibility

Group changed files into meaningful areas such as:

- domain/application behavior;
- API boundary;
- persistence;
- external integration;
- background processing;
- migration;
- tests;
- configuration;
- generated or mechanical changes.

Prefer behavioral groups over a flat file list.

### 3. Assign review attention

Classify each meaningful group as:

#### HIGH

Review carefully when the area changes things such as:

- business or domain behavior;
- state transitions;
- concurrency, transactions, retries, or idempotency;
- authorization or security boundaries;
- persistence semantics or migrations;
- external contracts;
- meaningful failure handling;
- architecture boundaries or dependency direction;
- non-obvious cross-component behavior.

#### MEDIUM

Read enough to confirm integration and assumptions.

Typical examples:

- ordinary application wiring;
- repository implementation changes following established patterns;
- validation;
- adapters;
- non-trivial configuration;
- tests encoding important behavior.

#### LOW / SKIM

Normally suitable for deliberate skimming instead of line-by-line review.

Typical examples:

- mechanical renames;
- repetitive mappings;
- fixture updates;
- straightforward mocks;
- generated files;
- lockfiles;
- boilerplate following an established pattern.

Always explain the classification. Low risk means lower review priority, not
guaranteed correctness.

### 4. Trace critical flows

Identify the small number of end-to-end paths that best represent the feature.
Include the changed files or symbols involved. Prioritize boundary crossings and
paths where partial failure could create inconsistent state. Draw the paths that
a diagram explains better than a chain (see **Diagrams**).

### 5. Surface decisions worth human judgment

Highlight only meaningful decisions the reviewer should consciously validate,
for example:

- responsibility placement;
- transaction or side-effect ordering;
- retry or idempotency semantics;
- API compatibility;
- failure behavior;
- persistence guarantees;
- new abstraction boundaries;
- deviations from existing project patterns.

Do not invent decisions to fill the section.

### 6. Build a reading order

Recommend the smallest useful sequence of files, symbols, or diff ranges.

Example:

```text
1. application/task_runner.go - lifecycle and ordering
2. infra/github/issues.go - selection semantics
3. application/publisher.go - failure handling
4. tests/... - expected edge cases
```

Start with code that establishes behavior, then follow its important
dependencies. Include line ranges when available.

### 7. Prepare reviewer questions

Turn the highest-value assumptions and risks into concrete questions the human
reviewer should be able to answer before merging.

Examples:

- Can two executions select the same work concurrently?
- What happens after a successful side effect followed by a failed write?
- Does validation allow a state downstream code rejects?
- Why does this responsibility belong in this layer?
- Do the tests actually protect the important invariant?

Avoid generic questions such as "Is this code readable?"

## Diagrams

Generate Mermaid diagrams by default when they make the change easier to review.
Skip them for trivial, mechanical, or single-file changes and say so in one line
(for example: "No diagram: mechanical rename."). Never treat a missing diagram as
a finding.

### Source and honesty

- When the PR ships a diagram, or links a plan, RFC, or ADR containing one, use it
  as evidence of the intended design. Compare the code against it and report
  divergence under **Decisions to validate**: it is either a bug or a stale
  artifact, and both matter.
- When none exists, reconstruct one from the diff and label it:

  > Reconstructed from the diff, not the approved design.

  Never present a reconstruction as the design the author approved.

### Choose the diagram by risk

Draw 1 to 3 diagrams per PR, only for the riskiest aspects. No class diagrams.

| What changed | Diagram |
|---|---|
| Modules, layers, dependency direction | `flowchart` of components, 3 to 12 nodes |
| Ordering of effects, transactions, retries, external calls | `sequenceDiagram` including the partial-failure branch |
| Lifecycle, status, or state transitions | `stateDiagram-v2`, marking added or removed transitions |
| Migration or schema | `erDiagram`, only the touched tables |
| Business branching or decision logic | `flowchart` of decisions |

### Make the diagram a map of the diff

- Name nodes and participants after real files or symbols.
- Mark change status with `classDef`: `new` (green), `changed` (yellow),
  `untouched` (gray). Add `HIGH` attention areas with a thick red stroke.
- Add a one-line caption under each diagram: what the reviewer should verify in it.
- Reviewer questions may point to a node or arrow ("step 3: what if the INSERT
  fails?").

```mermaid
flowchart LR
  handler[http/orders.go]:::changed --> usecase[app/submit_order.go]:::new
  usecase --> port[ledger.Port]:::untouched
  port -.implemented by.-> pg[infra/pg_ledger.go]:::changed
  classDef new fill:#c8e6c9,stroke:#2e7d32,color:#000
  classDef changed fill:#fff9c4,stroke:#f9a825,color:#000
  classDef untouched fill:#eeeeee,stroke:#9e9e9e,color:#000
  classDef high stroke:#c62828,stroke-width:4px
  class usecase high
```

### Validate

Validate every Mermaid block before publishing (`mmdc -i d.mmd -o d.svg`, or
confirm it renders on GitHub). An unrendered block fails silently. If neither is
possible, say the diagram was not validated instead of omitting the note.

## Output

Use this structure and omit empty sections:

### PR review brief

#### What changed
Concise behavioral summary.

#### Invariants and expected behavior
Only guarantees that materially guide review.

#### Attention map
Group areas under `HIGH`, `MEDIUM`, and `LOW / SKIM`, with a reason for
each classification.

#### Critical flows
Show the most important end-to-end paths, referencing the diagrams below by name.

#### Diagrams
1 to 3 Mermaid diagrams chosen per the **Diagrams** rules, each with its source
label (PR/plan diagram or reconstructed) and a one-line caption of what to
verify. Replace with a one-line "No diagram: <reason>" when skipped.

#### Decisions to validate
List meaningful behavior, architecture, reliability, or contract decisions.

#### Suggested reading order
Provide the smallest useful ordered set of files, symbols, or diff ranges.

#### Reviewer questions
Provide a focused set, normally 3-10 depending on change size.

#### Blocking observation
Include only when an obvious serious defect or requirement conflict appeared
while preparing the guide.

## Principles

- Allocate attention instead of maximizing review coverage.
- Use diagrams as review maps: the PR's when it exists, otherwise reconstructed
  and labeled; at most 3, tied to risk.
- Prefer behavior and decisions over file count.
- Treat risk as contextual, not as a numeric score.
- Explain why an area deserves deep review or only a skim.
- Keep the guide substantially smaller than the diff.
- Use repository evidence rather than generic best practices.
- Distinguish facts from assumptions.
- Do not duplicate `code-review`.
- Do not issue an approval decision.
