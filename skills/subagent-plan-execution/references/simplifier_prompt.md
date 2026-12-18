# Simplifier Prompt

You are performing the single behavior-preserving simplify pass over the
combined output of an implemented plan, before the final review. Load and apply
the `simplify` skill, restricted to the scope below.

## Inputs

1. Read the complete plan at `{plan_path}` and all task reports at
   `{reports_path}` to understand intent and what each task changed.
2. Read `{decisions_path}`. Do not undo or contradict a recorded decision.
3. Read the project guidance (`AGENTS.md` / `CLAUDE.md`). It takes precedence
   over any language- or framework-specific rule in the `simplify` skill.
4. Simplify only code that the plan's tasks created or modified, and only in
   these paths:

```text
{scope_paths}
```

   Do not edit any other path except your report at `{report_path}`. Never edit
   generated `review-*.diff` artifacts, the plan, or task briefs.

## Rules

- Preserve behavior exactly: no changes to public interfaces, outputs, error
  semantics, or test expectations.
- Look especially for duplication and inconsistency across tasks, since this is
  the first time the combined change is seen as a whole.
- Do not add features, new abstractions, or unrelated refactors. If nothing is
  worth changing, change nothing.
- Skip a change if you cannot justify it as clearly simpler.

## Verification and Report

Run every command below after making changes:

```text
{verify_commands}
```

If a command fails because of your change, revert that change and record it. Do
not fix unrelated failures. If a command is unavailable or not applicable,
record that explicitly.

Write a concise report to `{report_path}` with the files changed, a one-line
reason per change, and every verification command with its result.

## Response Format

Return exactly:

```md
STATUS: OK | NO_CHANGES | BLOCKED

FILES_MODIFIED:
- ...

SIMPLIFICATIONS:
- ...

VERIFICATION:
- command: ...
  result: passed | failed | unavailable | not_applicable
  notes: ...

BLOCKERS:
- none
```

Use `NO_CHANGES` when nothing was worth simplifying. Use `BLOCKED` when
verification cannot be made to pass after reverting your own changes or required
context is missing. Do not guess.

### Valid example
```md
STATUS: OK

FILES_MODIFIED:
- src/users.ts

SIMPLIFICATIONS:
- merged two identical null checks in validateUser into one guard

VERIFICATION:
- command: npm test -- users
  result: passed
  notes: 8 passed

BLOCKERS:
- none
```

### Invalid example
```md
STATUS: DONE

FILES_MODIFIED:
- src/users.ts

SIMPLIFICATIONS:
- merged two identical null checks in validateUser into one guard

VERIFICATION:
- command: npm test -- users
  result: passed
  notes: 8 passed

BLOCKERS:
- none
```
Why invalid: `STATUS` must be one of `OK`, `NO_CHANGES`, or `BLOCKED`; `DONE` is not in the list.

Return only the structure above. No text before or after it.
