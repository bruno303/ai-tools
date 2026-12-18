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
