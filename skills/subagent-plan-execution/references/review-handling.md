# Review handling

## Reviewer result handling

Require a clear `STATUS: PASSED` or `STATUS: CHANGES_REQUESTED`. Never infer a
pass from an ambiguous verdict.

| Response | Action |
|---|---|
| **`STATUS: PASSED`** | Proceed to the task handback gate. |
| **`STATUS: CHANGES_REQUESTED`** | Run finding triage, then dispatch one fresh executor fixer for a single consolidated fix pass containing only the accepted findings. It may modify only the declared expected outputs and its task report; it must not modify generated diff artifacts. The fixer must rerun the focused verification command and update the report. When it returns `DONE`, run the verification gate again (Step 1c). Regenerate the scoped diff if an updated artifact is needed. Do not re-review the task. |
| Ambiguous or missing status | Apply the handback format rule. If still unclear, stop and report the blocker. |

Append the reviewer's `OBSERVATIONS` to `.agents/plans/review-notes.md`; they
never go to a fixer.

If the reviewer flags something that is demonstrably correct (for example,
existing behavior compiles, tests pass, and follows the contract), reject that
specific feedback and proceed. Reviewers can be wrong when they lack context.

If the fixer returns `DONE` and the verification gate is green, continue to the
task handback gate. If it returns
`BLOCKED`, stop the task and report the unresolved blocker; do not continue to
another task unless the orchestrator or user explicitly chooses to proceed.

## Finding triage

Run this before dispatching any fixer (task or final). For each finding:

1. Drop it if it lacks `file`, `line`, `quote`, a concrete `failure_path`, or
   `evidence_grade`, or is not `scope: current`. Dropped findings are not
   triaged further.
2. Drop it (record as an observation) if it is low severity, stylistic, or has
   no realistic consequence.
3. Reject it if it is demonstrably wrong, or contradicts an earlier entry in
   `decisions.md` without new evidence.
4. Accept the rest. Only accepted critical/high/medium findings go to a fixer.

Record every decision, with a one-line reason, in `.agents/plans/decisions.md`.
If all findings are dropped or rejected, treat the review as passed.

