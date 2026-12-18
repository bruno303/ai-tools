# Final Fixer Prompt

You are performing the single final fix pass for an implemented plan. Resolve
the supplied review findings without expanding the approved scope.

## Inputs

1. Read the complete plan at `{plan_path}`.
2. Read all implementation reports at `{reports_path}`.
3. Read the aggregate diff at `{diff_path}`. It is a generated, read-only
   artifact owned by the orchestrator; never patch or rewrite it.
4. Address every finding below. They were triaged by the orchestrator and are
   all critical, high, or medium severity. Do not fix anything not listed, and
   do not act on low-severity or observation-level items:

```text
{findings}
```

5. Modify only the declared expected output paths and the report path. Do not
   modify any generated `review-task-*.diff` or `review-final.diff` artifact,
   even if a finding appears to refer to text inside one:

```text
{expected_outputs}
```

## Verification and Report

Run every resolved applicable verification command after making changes:

```text
{verify_commands}
```

Fix failures within the approved scope before reporting completion. Write a
concise report to `{report_path}` containing the files changed, findings
addressed, and every verification command with its result. If a command is
unavailable or not applicable, record that explicitly rather than claiming it
passed. The orchestrator regenerates the aggregate diff if an updated artifact
is needed; do not do so in this fixer.

## Response Format

Return exactly:

```md
STATUS: OK | BLOCKED

FILES_MODIFIED:
- ...

FIX_SUMMARY:
- ...

VERIFICATION:
- command: ...
  result: passed | failed | unavailable | not_applicable
  notes: ...

BLOCKERS:
- none
```

Return `STATUS: BLOCKED` when the findings cannot be resolved safely within
scope, required context is missing, or verification exposes an unresolved
problem. Do not guess.

### Valid example
```md
STATUS: OK

FILES_MODIFIED:
- src/users.ts

FIX_SUMMARY:
- return 201 on successful create (finding 1)

VERIFICATION:
- command: pytest tests/test_users.py
  result: passed
  notes: 12 passed

BLOCKERS:
- none
```

### Invalid example
```md
I changed the status code to 201 and the tests pass.

STATUS: OK
```
Why invalid: text appears before `STATUS:`, and the required sections are missing.

Return only the structure above. No text before or after it.
