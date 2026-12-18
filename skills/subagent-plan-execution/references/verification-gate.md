# Verification Gate

Load this file the first time a task worker returns `DONE`. It defines the
deterministic check the orchestrator runs itself before any reviewer sees the
task. A command's exit code outranks every worker's self-reported result.

## When it runs

- After the implementer returns `DONE` (Step 1c), before the scoped review.
- After a task-scoped fixer returns `DONE` (it changed code after the last gate).
- After each mechanical fix round below.

The final fixer is covered by the final quality gate (Step 3), not by this file.

The gate is on by default. `verify-gate: off` in `plan.md` disables it; then the
handback gate falls back to the report's recorded evidence (Step 1e).

## Commands

Run, in this order, from the project root:

1. The task's `{verify_command}`.
2. Each command listed under `verify-gate:` in `plan.md`, if present (for
   example the project's build or lint command). List form:

   ```markdown
   verify-gate:
     - npm run build
     - npm run lint
   ```

Do not invent commands. If the task's verify command was established as not
applicable and `plan.md` declares no `verify-gate:` commands, record
`gate: not_applicable` with the reason and continue.

## Procedure

1. Run each command with its combined output written to
   `.agents/plans/gate-task-N.log` (overwrite per run) and capture the exit
   code. Stop at the first command with a non-zero exit code. Example:

   ```bash
   { <command>; } > .agents/plans/gate-task-N.log 2>&1; echo "exit=$?"
   ```

2. **Green** (every command exited 0): record the result in `state.md` and
   continue to the scoped review. Read nothing else from the log.
3. **Red** (a command failed): read only the last ~80 lines of the log
   (`tail -n 80 .agents/plans/gate-task-N.log`) and start a mechanical fix round.

## Mechanical fix round

1. Send the failing command and the raw log tail, unedited and unsummarized, to
   the executor that produced the change. Continue that same worker if the
   runtime supports resuming a worker; otherwise dispatch a fresh executor with
   the original implementer prompt (same placeholders) plus this section:

   ````markdown
   ## GATE_FAILURE (round R of 2)

   The orchestrator ran this command and it failed:

   command: <failing command>
   exit_code: <code>

   Last lines of output:
   ```text
   <raw tail, ~80 lines>
   ```

   Fix only what makes this command fail. Stay within the expected outputs.
   Rerun the command, update your report, and return DONE or BLOCKED.
   ````

2. The worker's scope rules do not change: it may modify only the declared
   expected outputs and its task report.
3. When the worker returns `DONE`, rerun the whole gate (all commands, from the
   first). When it returns `BLOCKED`, apply the normal implementer result
   handling.
4. Cap: **2 mechanical rounds per gate run**. If the gate is still red after
   round 2, stop mechanical fixing and treat the task as
   `BLOCKED: verification gate failed` with the log tail as the blocker. Then
   follow the normal `BLOCKED` handling in Step 1b: add context, clarify the
   brief, or split the task, and re-dispatch once. If that retry also ends red,
   stop the task and report the failure.

## Recording

Write one line per gate run to `state.md`, for example:

```text
task-3 gate: passed (after 1 mechanical round) — pytest tests/test_users.py; npm run lint
task-4 gate: failed (2 mechanical rounds) — pytest tests/test_orders.py exit=1, escalated
task-5 gate: not_applicable — docs-only task, no verify-gate commands
task-6 gate: off — plan sets verify-gate: off
```

Pass the latest gate line to the reviewer as `{gate_result}`.

## Handback when the gate is off

With `verify-gate: off`, the orchestrator should not automatically rerun the
same successful command. Rerun focused verification only when the report lacks
required evidence, a fixer changed code after the previous result, the plan
explicitly requires orchestrator-side verification, or there is a concrete
reason to distrust the result. If verification remains unavailable or fails,
record it and continue only if the orchestrator or user explicitly chooses to
proceed.
