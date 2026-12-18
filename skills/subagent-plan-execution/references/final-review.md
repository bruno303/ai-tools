# Final aggregate review

After all tasks pass their handback gates and the simplify pass completes, generate
`.agents/plans/review-final.diff` from the implementation baseline. This diff
is cumulative by design and must include every approved task's final output
changes, including changes made by fixers and the simplifier. Use the union of the approved task
scopes, preserve new/deleted/renamed files, and do not use only the last task's
diff. Generated plan, report, and review artifacts are inputs to the workflow,
not implementation changes to review.

Read `references/final_reviewer_prompt.md` and dispatch one fresh reviewer
worker with:

- the plan path, `.agents/plans/plan.md`;
- the report paths, `.agents/plans/task-N-report.md` for each task;
- the aggregate diff path, `.agents/plans/review-final.diff`;
- `.agents/plans/decisions.md` as `{decisions_path}`.

The reviewer reads these files itself. Do not paste their contents into the
dispatch prompt; this keeps the reviewer's context to what it actually needs.

If the final reviewer returns `STATUS: PASSED`, proceed to the final quality
gate. If it returns `STATUS: CHANGES_REQUESTED`, run finding triage, then
dispatch one final consolidated executor fixer with the accepted critical, high,
and medium findings only. Append the reviewer's `OBSERVATIONS` and any low items
to `review-notes.md`. The fixer may not edit generated
diff artifacts. If the fixer returns `STATUS: OK`, regenerate the aggregate
artifact if needed and run the final quality gate. If it returns
`STATUS: BLOCKED`, stop and report the unresolved blocker; do not dispatch
another reviewer or automatic fix loop.
