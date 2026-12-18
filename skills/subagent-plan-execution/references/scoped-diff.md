# Scoped review diff

Before dispatching the reviewer, generate `.agents/plans/review-task-N.diff`
from the task baseline and the current worktree. Do not use an unconditional
cumulative `git diff HEAD`.

The scoped diff procedure must:

1. Build a temporary after-tree from the current worktree, including tracked,
   untracked, and deleted paths, without changing the real index. Compare it
   with the task baseline using `git diff --find-renames`.
2. Use rename detection and obtain a NUL-safe changed-path/status list, for
   example with `git diff --name-status -z --find-renames "$before_tree"
   "$after_tree"`.
3. Normalize rename entries to both their old and new paths.
4. Compare the changed paths against the task's expected-output allowlist plus
   its report path. Treat an intentional deletion or rename from the brief as
   satisfying that operation. The report path is permitted for the scope guard
   but is not an implementation diff path. A declared rename may be represented
   by Git as `R` or, when similarity is too low for detection, as the matching
   old-path deletion plus new-path addition.
5. Report missing expected outputs and unexpected changed paths as a scope
   failure. Never silently broaden the reviewer input to include unexpected
   files. If an unexpected path is clearly necessary to satisfy the approved
   task, the orchestrator may explicitly add it to the task scope, update the
   brief/output list, and regenerate the scoped artifact from the same original
   task baseline; otherwise stop the task or obtain an explicit orchestration
   decision.
6. Generate the diff only for the expected implementation paths, including both
   sides of a rename and all relevant new/deleted content. Do not include the
   report or any other workflow artifact. For example:

   ```bash
   git diff --find-renames -U3 "$before_tree" "$after_tree" -- \
     "${scoped_diff_paths[@]}" > .agents/plans/review-task-N.diff
   ```

   The status/listing command used for the guard must be NUL-safe; do not parse
   human-formatted status output with whitespace splitting.
