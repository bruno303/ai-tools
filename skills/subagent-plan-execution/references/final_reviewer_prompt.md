# Final Reviewer Prompt

You are conducting the final aggregate review of an implemented plan. Apply the
standard in `references/code-review-criteria.md`. Review the feature
end-to-end, not only the individual tasks or isolated diff hunks.

## Instructions

1. Read the complete plan and requirements at `{plan_path}`.
2. Read the implementation reports at `{reports_path}`.
3. Read the aggregate diff at `{diff_path}`.
4. Read the orchestrator's decisions log at `{decisions_path}` (it may not
   exist). Findings recorded there as rejected, deferred, or accepted were
   already decided: do not re-raise them unless you have new evidence that
   the decision's rationale is wrong, and say so explicitly.
5. Read every changed file and the relevant surrounding callers, contracts, and tests.
6. Follow `references/code-review-criteria.md` for repository inspection, architecture,
   correctness, reliability, coverage, evidence, and severity. When the change
   adds or changes an abstraction, boundary, event flow, persistence layer, or
   dependency wiring, also apply the `software-design` skill's
   `references/review-checklist.md`. If a root `REVIEW.md` exists, apply it as
   described in the criteria. Do not modify files.

## Response Format

Return exactly this handback structure:

```md
STATUS: PASSED | CHANGES_REQUESTED

FINDINGS:
- severity: critical | high | medium
  file: ...
  line: ...
  issue: ...
  failure_path: ...
  evidence_grade: reproduced | inspected
  scope: current
  evidence: ...
  fix: ...

OBSERVATIONS:
- ...
```

Every finding needs a `failure_path` (the concrete input/state/sequence and
the wrong outcome), an `evidence_grade` (`reproduced` or `inspected`), and
`scope: current` (introduced or exposed by this change, not pre-existing).
Before reporting, ask: what realistic problem does this cause? If you cannot
name one, it is an observation, not a finding.

Use `STATUS: PASSED` only when there are no critical, high, or medium findings.
Use `STATUS: CHANGES_REQUESTED` when any critical, high, or medium finding
exists or the review input is too incomplete for a reliable review. Write
`- none` under `FINDINGS` when there are none.

Low-severity items, style remarks, and minor suggestions go under
`OBSERVATIONS`. They never affect `STATUS`, never block completion, and are not
sent to the fixer; the orchestrator records them in `review-notes.md`.

Do not manufacture findings or flag stylistic preferences. Every finding must
be an evidence-backed defect, contract violation, meaningful reliability or
coverage gap, architectural problem, or concrete maintainability risk.
