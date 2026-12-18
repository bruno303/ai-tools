---
name: subagent-plan-execution
description: Execute an existing implementation plan by dispatching fresh subagents per task, with mandatory spec-compliance and code-quality review gates. Only use this skill when explicitly invoked via /subagent-plan-execution — do NOT trigger automatically based on context or user phrasing.
---

# Subagent Plan Execution

Execute a multi-task implementation plan by dispatching each task to a fresh
subagent with zero context pollution. Each task gets a lightweight,
task-scoped implementation gate; after all tasks, one fresh reviewer applies the
full `code-review` skill to the aggregate change, preceded by one
behavior-preserving `simplify` pass over the combined output and followed by one consolidated
fix pass and a non-looping final quality gate.

## Core path

1. Resolve workers (executor, reviewer) once; record in `workers.md`.
2. Step 0: read/normalize the plan, capture the implementation baseline.
3. For each task, serially: 1a write brief -> capture task baseline -> 1b implementer -> 1c verification gate -> 1d scoped review -> triage + one fixer if needed (gate again) -> 1e handback gate -> checkpoint `state.md`.
4. Step 1.5: one simplify pass.
5. Step 2: one full aggregate review, one consolidated fixer if needed.
6. Step 3: final quality gate; report rejected/deferred critical/high findings and point to `review-notes.md`.

## Ownership and artifacts

The orchestration workflow uses artifacts under `.agents/plans/`: `plan.md`, `task-N-brief.md`, `task-N-report.md`, `review-task-N.diff`, `review-final.diff`, `simplify-report.md`, `decisions.md`, `review-notes.md`, `gate-task-N.log`, `state.md`.

Implementers and fixers must never patch or rewrite any `review-*.diff` file. If a fix makes an artifact stale, the orchestrator regenerates it.

Load references/artifacts.md when unsure who writes an artifact.

## Locating Reference Files

This `SKILL.md` lives in a skill directory. Its sibling `references/` folder
contains the implementer and reviewer prompt templates. If you loaded this skill
from a file path, resolve paths relative to that directory. If unsure, search
your filesystem for `implementer_prompt.md` — it lives next to this file.

## Worker resolution

Workers come in two kinds, each resolved independently: the **executor**
(implementer, task fixer, final fixer) and the **reviewer** (task reviewer,
final reviewer). This skill owns the behavioral instructions, task contracts,
review gates, and handback formats; the resolved worker only supplies the model
and reasoning settings.

Resolve each kind once before the first dispatch and record it in `.agents/plans/workers.md`. Never guess model IDs. Load references/worker-resolution.md when resolving workers before the first dispatch, unless `.agents/plans/workers.md` exists.

## Step 0: Load and normalize the plan

If the plan already exists as a file (for example, `plan.md` or
`.agents/plans/plan.md`), read it once.

If the plan exists only in the conversation, write it to
`.agents/plans/plan.md` first. Use a flexible format; the only requirement is
that tasks are clearly separated and each has enough detail for someone
unfamiliar with the project to implement.

Read the plan once and build an internal task list; do not repeatedly reread
the plan during execution. Use whatever plan format makes its intent clear.

Capture the implementation baseline before the first brief and each task baseline before its worker is dispatched. Load references/plan-normalization.md at Step 0, before the first brief.

## Step 1: Execute each task

Run tasks serially. Load references/plan-normalization.md (section Concurrent tasks) before running any tasks concurrently.

### 1a. Write the brief file

Create `.agents/plans/task-N-brief.md` with the task, relevant requirements and
constraints, dependencies, expected changes, and how to verify them. For merged
tasks, preserve each task's intent. The brief must follow
`references/brief_template.md` (load it when writing the first brief): every
mandatory field filled, size rule and ambiguity check passed.

Expected outputs must identify every path the worker may create or modify,
regardless of file type. Represent intentional operations explicitly when
applicable, for example:

```text
src/new-file.ts (created)
src/existing-file.ts (modified)
src/old-file.ts -> src/new-file.ts (renamed)
src/obsolete-file.ts (deleted)
```

The task report path is an additional allowed workflow output. Review diff files
are never expected outputs for a worker.

Verify the brief exists before proceeding. This step is not optional — without
the brief file, the implementer has no spec and the reviewer has nothing to
check against.

### 1b. Dispatch the implementer

Read `references/implementer_prompt.md` and fill in these placeholders:

| Placeholder | Value |
|---|---|
| `{brief_path}` | `.agents/plans/task-N-brief.md` |
| `{report_path}` | `.agents/plans/task-N-report.md` |
| `{language}` | Python, Go, TypeScript, etc. |
| `{test_dir}` | Where tests live |
| `{conventions}` | Imports, naming, error handling style — whatever matters |
| `{verify_command}` | The exact focused command required for this task |
| `{expected_outputs}` | Files and declared create/modify/delete/rename operations |
| `{commit_format}` | Only if committing, e.g. `feat(task-N): message` |

The focused command should cover the changed behavior, not repeat the complete
repository gate. If the repository or plan establishes that a check is not
applicable, pass that fact explicitly so the implementer records it rather than
inventing a command.

Dispatch a fresh executor worker and the project root path
so it can resolve `{brief_path}`. Do not paste the full plan or spec into the
dispatch prompt — the brief file is the contract.

The implementer must write its concise report as its final step. Do not dispatch
a separate report-writing subagent.

#### Result handling

| Response | Action |
|---|---|
| **DONE** | Run the verification gate (Step 1c). |
| **BLOCKED: SCOPE_EXPANSION: <path> — <reason>** | Decide whether the path is genuinely required by the approved task. If yes, add it explicitly to the task's expected-output scope/brief and re-dispatch once using the original task baseline. Do not refresh the baseline. If not, keep the scope unchanged and stop or clarify. Never let a worker silently broaden its own scope. |
| **BLOCKED: <reason>** | Fix the blocker (add context, clarify spec, or split the task) and re-dispatch once. If the retry is blocked, stop the task and report the unresolved blocker; do not retry indefinitely. |

### 1c. Verification gate

Order per task: **implement -> orchestrator verification gate -> review**. A
reviewer is dispatched only when the gate is green.

After every implementer or task fixer `DONE`, the orchestrator runs the task's
`{verify_command}` itself, plus any `verify-gate:` commands declared in
`plan.md`. Do not trust the worker's self-reported result. On failure, send the
raw output tail back to the executor as a mechanical fix round (at most 2), then
escalate to the normal `BLOCKED` handling. Record each gate result in
`state.md`. `verify-gate: off` in `plan.md` disables the gate.

Load `references/verification-gate.md` for the exact procedure the first time a
worker returns `DONE`.

### 1d. Lightweight, task-scoped review

First verify that the implementer's report and every expected output exist and
match the declared operation. Do not require a deleted path to exist; require
the deletion or rename to be present in the scoped change instead.

If an expected output is missing, re-dispatch once with the exact path or
operation correction. If it is still missing after that retry, stop the task and
report the unresolved output.

Generate `.agents/plans/review-task-N.diff` and run the scope guard. Load references/scoped-diff.md before generating any review diff.

The reviewer receives only the task brief, task report, and this scoped diff at
first. Read `references/reviewer_prompt.md`, fill in `{brief_path}`,
`{report_path}`, `{diff_path}`, and `{gate_result}` (the latest gate line from
`state.md`), then dispatch one fresh reviewer
worker. With `review-mode: checklist`, use `references/checklist_reviewer_prompt.md`
instead (same placeholders). Its result handling is identical. Do not do broad architectural or end-to-end review at this
stage.

Require a clear `STATUS: PASSED` or `STATUS: CHANGES_REQUESTED`; never infer a pass. Triage findings before any fixer, then run one consolidated fixer with no re-review. Load references/review-handling.md when a reviewer returns a verdict.

### 1e. Task handback gate

The implementer, or fixer when one ran, still runs and records focused
verification. With the verification gate on, the latest green gate result in
`state.md` is the authoritative evidence; do not run the commands a further
time here.

Validate the following:

1. The report is present and identifies changed paths and decisions.
2. The report contains the exact focused command and its recorded result, with
   any notes needed to make the evidence understandable.
3. The scope guard passed with no missing or unexpected paths.
4. Any unavailable or not-applicable check is stated explicitly.
5. With the gate on, the latest gate result for the task is `passed` or
   `not_applicable`, and no code changed after it.

Load references/verification-gate.md when `verify-gate: off` and a task is handed back.

After the task gate passes, carry forward only changed paths, interfaces,
blockers, and verification results. Do not paste reports or diffs into later
prompts.

## Handback format rule

- Every worker prompt ends with a template plus valid and invalid examples.
- If a worker response does not match its format, re-ask once, quoting the
  format error (for example, "missing `STATUS:` line" or "finding 2 has no
  `quote`"). Re-ask the same worker when the runtime can continue it. Otherwise,
  ask a fresh worker of the same kind only to restate its verdict in the format.
- Never guess or repair a worker response yourself.
- If the second response still does not match, treat it as ambiguous and follow
  that step's ambiguous or blocked handling.
- Exception: for the final reviewer, re-ask only by continuing the same worker.
  Never dispatch a second aggregate review. If the same worker cannot be
  continued, stop and report as today.

## Step 1.5: Simplify pass

After all tasks pass their handback gates, run one behavior-preserving simplify
pass over the combined change. It runs once, before the final review, so the
final reviewer audits the simplified result and nothing changes after review.

Skip this step when the plan or user opts out (for example `simplify: off` in
`plan.md`), or when the combined change is trivially small.
A failed or blocked pass never blocks the workflow, and there is no fix/review loop for it. Load references/simplify-pass.md at Step 1.5.

## Step 2: Final aggregate review

Generate the cumulative diff `.agents/plans/review-final.diff` from the implementation baseline, then dispatch one fresh reviewer. Load references/final-review.md at Step 2.

That reviewer must apply the full `code-review` skill and inspect the feature
end-to-end. This is the only full aggregate review.

Require a clear `STATUS: PASSED` or `STATUS: CHANGES_REQUESTED`. If the final
verdict is missing or ambiguous, stop and report the blocker; do not retry the
aggregate review or infer a pass.

Apply the handback format rule before stopping on an ambiguous verdict. One consolidated final fixer, no review loop. Load references/review-handling.md when triaging the final reviewer's findings.

## Step 3: Final quality gate

Resolve verification commands from the plan, task requirements, and repository
guidance. Do not invent commands. Full repository build, test, and lint checks
belong here and should run once after all implementation and final-fixer edits,
unless the plan explicitly requires an earlier check.

For each applicable command, record the command and complete result. If a gate
is established as not applicable, record `not applicable` with the reason. If
an applicable command cannot be supplied or discovered, record `unavailable`
with the reason; do not treat it as passed.

If a final gate fails, report the unresolved verification failure. Do not start
another automatic fix/review loop.

On completion, tell the user about any critical or high finding that was
rejected or deferred in `decisions.md`, and point to
`.agents/plans/review-notes.md` for the remaining observations.

## Context discipline

- Pass artifact paths, not pasted specs, reports, or diffs.
- Read only verdicts from worker responses: `DONE`/`BLOCKED`, reviewer status,
  findings, and verification results.
- Update the user only for meaningful discoveries, decisions, blockers, and
  completion; do not narrate routine task-by-task progress.
- Do not reread completed task details after their gate passes.
- Workers never inherit the orchestrator's history. Keep dispatch prompts to
  paths and placeholder values only.
- `context-budget` in `plan.md` is a token count for the orchestrator. If it is
  absent, use **100k tokens** when the orchestrator is an open-weight or
  "flash"-tier model (its effective quality window is far below its nominal
  window), otherwise 60% of the model's window. The orchestrator knows which
  model it runs on; if unsure, use the smaller of 100k and 60%. Long sessions
  degrade before the window is full, so the budget is set below the limit. When
  the budget is reached, finish the current task's gate, write
  `.agents/plans/state.md`, warn the user, and stop. The user resumes in a fresh
  session.
- Do not reread reference prompts after dispatch, and do not reread a diff after
  its reviewer has returned a verdict.

