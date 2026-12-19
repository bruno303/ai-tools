# Review contract

This file mirrors the parts of the `code-review` skill that this skill uses, so
`code-review-large` works on its own. When you change one copy, change the other.
`tests/test_review_contract.py` checks that the finding fields and the verdict
names still match.

## Writing style

Write so a busy engineer understands each point on the first read.

- Use plain, everyday words. Prefer "use" to "utilize", "fix" to "remediate",
  "break" to "regress".
- Short sentences. One idea each. Lead with the point, then the reason.
- Say what happens, not what "may potentially" happen. Name the file, the input
  and the result: "`save()` writes the file before it checks the size, so a
  too-large input leaves a broken file on disk."
- Each field of a finding is one to three sentences. Cut background the author
  already knows.
- No filler, no stacked hedges, no praise padding. If you are unsure, move the item
  to Observations instead of softening the wording.
- Keep technical terms that are the real name of the thing. Explain a term only
  when the reader may not know it.
- Write in the language the user is using.

## Severity

Do not inflate severity.

- **Critical**: likely data loss, a serious security hole, a severe production
  failure, unrecoverable corruption, or a fundamentally broken feature.
- **High**: a significant correctness bug, a substantial reliability issue, a likely
  regression, broken core behavior, a serious architecture violation, or a failure on
  a common or important path.
- **Medium**: a real edge-case bug, a maintainability problem with concrete future
  cost, an inconsistency with project patterns, incomplete failure handling, a test
  gap around important behavior, or a feature contradiction with limited impact.
- **Low**: a small improvement with a concrete engineering benefit. Never style
  taste.

## Evidence grades

- **Reproduced**: a command or test shows the failure.
- **Inspected**: the code path and the contract prove the failure, but nothing
  runnable reproduces it.
- **Speculative**: plausible, with no concrete trigger in the current code.

Only `Reproduced` and `Inspected` items are findings. `Speculative` items are
observations, with no severity. A finding with no concrete failure path is an
observation.

A finding that rests on a project rule needs two quotes: the rule and the line that
breaks it. Read the rule's intent and its stated exceptions. If the code does what the
rule protects, it is not a violation.

## Scope

- `Current behavior`: the change introduces or exposes the problem.
- `Pre-existing`: the problem exists in the base and the change neither adds nor
  worsens it. Confirm against the base first. Never blame the author for it.
- `Future risk (latent)`: only a later change to the code or protocol triggers it.

## Finding format

For every finding:

```markdown
## [Severity] Short title

**Location:** file and function or line.
**Problem:** what is wrong.
**Why it matters:** the realistic impact.
**Evidence:** the quoted line, rule, test or contract. For a regression, the base
and the changed behavior.
**Failure path:** the concrete trigger in the current code.
**Evidence grade:** Reproduced | Inspected
**Check:** the command or inspection used, and its result.
**Scope:** Current behavior | Pre-existing | Future risk (latent)
**Suggested direction:** how to fix it, without dictating the code.
```

## Verdict

Choose one:

- **Approve**: no meaningful issues.
- **Approve with minor concerns**: only low-impact issues remain.
- **Changes requested**: one or more issues should be fixed before merge.
- **Major redesign required**: the approach does not fit the requirements or the
  architecture.

Explain the choice in a line or two. Order findings Critical, High, Medium, Low, and
by likely impact inside a level. Put `Pre-existing` findings in their own group; they
do not count toward the verdict. Start the findings with a one-line count, such as
`3 findings (1 High, 2 Medium), 1 pre-existing`.

## Principles

- Behavior before style. Correctness before elegance.
- Existing project conventions before generic best practice.
- Do not make claims without evidence, and do not add findings to look thorough.
- A smaller, verified report beats a larger, plausible one.
- When unsure whether something is a defect or a preference, leave it out unless the
  repository makes the issue concrete.
