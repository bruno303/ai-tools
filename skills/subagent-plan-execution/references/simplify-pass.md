# Simplify pass

1. Capture a simplify baseline of the current worktree (same `snapshot_tree`
   method as other baselines).
2. Build the scope as the union of the approved task scopes, excluding deleted
   paths and non-code artifacts.
3. Read `references/simplifier_prompt.md` and fill in `{plan_path}`,
   `{reports_path}`, `{decisions_path}`, `{scope_paths}`,
   `{verify_commands}` (the focused commands of the tasks touching the scope,
   or the equivalent gate), and `{report_path}`
   (`.agents/plans/simplify-report.md`). Dispatch one fresh executor worker.
4. Handle the result:

| Response | Action |
|---|---|
| **`STATUS: NO_CHANGES`** | Continue to Step 2. |
| **`STATUS: OK`** | Run the scope guard against the simplify baseline. Any path outside `{scope_paths}` plus the report is a scope failure: revert it or stop. Require the report to show passing verification. Then continue to Step 2. |
| **`STATUS: BLOCKED`** | Restore the simplify baseline for the touched paths, record the blocker in `review-notes.md`, and continue to Step 2 without simplification. Do not retry. |

Simplification is best-effort. A failed or blocked pass never blocks the
workflow, and there is no fix/review loop for it. Append a one-line summary to
`review-notes.md`.
