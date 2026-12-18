# Plan normalization

## Example plan

```markdown
# Plan: Feature Name

## Constraints and acceptance evidence
- Constraint: tokens expire after 15 minutes (global). Evidence: expiry test.
- Non-goal: no refresh tokens. Evidence: no refresh endpoint in the diff.

## Task 1: Add user authentication
**Files:** src/auth/login.ts, src/auth/middleware.ts
**Dependencies:** none

Implement JWT-based login endpoint at POST /auth/login...

## Task 2: Protect routes
**Files:** src/middleware/guard.ts
**Dependencies:** Task 1
...
```

Before dispatching workers:

1. Merge adjacent tasks when they are tightly coupled, touch the same area,
   would naturally be implemented and verified together, and do not benefit
   from an independent checkpoint. Never merge if the result breaks the size
   rule in `references/brief_template.md`.
2. Do not merge tasks that are independent, substantially different in
   context, individually complex, or meaningful checkpoints.
3. Preserve requirements and dependencies when consolidating tasks. A brief
   may summarize the plan, but must retain relevant constraints, non-goals,
   decisions, and verification expectations.
4. Use judgment to decide which plan details each worker needs. Resolve
   material ambiguity before dispatch rather than inventing requirements.
5. Record each task's dependency set and expected writable file scope.
6. Check expected paths and supporting callers, contracts, and configuration
   before dispatch, accounting for prerequisite outputs. Resolve material
   mismatches before the worker starts. Necessary supporting paths may be added
   to the brief explicitly; never silently broaden the writable scope.
7. Capture an implementation baseline after the plan file has been created and
   before the first task brief. Capture each task baseline after that task's
   brief has been created and verified, but before its worker is dispatched. A
   task baseline must represent the current worktree, not only `HEAD`, because
   earlier tasks may be uncommitted. Once captured, that task baseline is
   immutable for the lifetime of the execution unit, including scope expansion
   and its optional fix pass.

## Baselines

When Git is available, materialize each baseline in a temporary index/tree:
start an index at `HEAD` (or an empty index for a repository with no `HEAD`),
apply the current worktree with `git add -A` in the temporary index, and write a
tree. Do not alter the repository's real index. An equivalent snapshot may be
used in repositories without Git.

The helper commands for these snapshots are in `references/git-snapshots.md`;
load them only when you create a baseline. The plan, brief, and review artifacts are excluded from
implementation path allowlists. The task report is a separately permitted
workflow path; it is not an implementation output and is not included in the
reviewer diff.

## Concurrent tasks

Run tasks serially by default. Independent tasks may run concurrently only when:

- there is no dependency path between them;
- their declared writable scopes do not overlap; and
- each concurrent task runs in its own isolated worktree/workspace.

Do not run concurrent workers against the same worktree. After concurrent tasks
finish and pass their task gates, integrate their approved changes back into the
main worktree before continuing with later tasks. If integration conflicts,
stop and resolve the conflict explicitly rather than letting later workers run
against an ambiguous state. If isolated worktrees are unavailable, keep the
execution serial.
