# Git snapshot helpers

Used by `subagent-plan-execution` to capture baselines and scoped diffs without
touching the repository's real index. Keep the temporary index files outside the
repository.

```bash
snapshot_tree() {
  local index_path="$1"
  if git rev-parse --verify HEAD >/dev/null 2>&1; then
    GIT_INDEX_FILE="$index_path" git read-tree HEAD
  else
    GIT_INDEX_FILE="$index_path" git read-tree --empty
  fi
  GIT_INDEX_FILE="$index_path" git add -A -- .
  GIT_INDEX_FILE="$index_path" git write-tree
}

snapshot_dir=$(mktemp -d)
before_tree=$(snapshot_tree "$snapshot_dir/before.index")
# Dispatch the worker, then snapshot the resulting worktree:
after_tree=$(snapshot_tree "$snapshot_dir/after.index")
```

The orchestrator should remove `snapshot_dir` after the artifact has been
generated. Without Git, use an equivalent snapshot (for example a copy of the
changed paths under `snapshot_dir`).
