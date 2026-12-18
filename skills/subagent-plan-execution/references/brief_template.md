# Task Brief Template

The orchestrator fills this for every `task-N-brief.md`. Workers may be small or fast models, so the brief must leave nothing to guess.

## Mandatory fields

```markdown
# Task N brief

- **Task:** <one-sentence observable outcome>
- **Files:**
  - <path> (created|modified|deleted|renamed)
- **Signatures:** <full signature of every new or changed public symbol (function, method, type, endpoint), in the project's language; or `none`>
- **Test first:** <test name> in <test file> asserts <input -> expected output>
- **Imitate:** <one existing neighbouring file path> — <which pattern to copy>
- **Requirements:**
  1. <testable requirement>
  2. <testable requirement>
- **Constraints and non-goals:** <from the plan, relevant to this task>
- **Out of scope:**
  - <thing NOT to do or touch>
- **Verify:** `<verify_command>`
- **Dependencies:** <prior tasks whose outputs this task relies on, or `none`>
```

## Rules

- Size rule: a task touches at most ~3 production files (tests excluded) and is checked by one focused verify command. Otherwise split it.
- Ambiguity check: if a fast model could reasonably implement the task two different ways, the brief is not done. Add the missing decision (signature, data shape, error behaviour, placement).
- Unknown path: never guess. Use `TBD (resolve during execution prep)` in the plan. The orchestrator resolves it before writing the brief. A brief sent to a worker contains no `TBD`.

## Example

```markdown
# Task 1 brief

- **Task:** Reject usernames longer than 32 characters with a ValueError.
- **Files:**
  - src/users/validation.py (modified)
  - tests/users/test_validation.py (modified)
- **Signatures:** `def validate_username(name: str) -> None` raises `ValueError` when `len(name) > 32`.
- **Test first:** `test_validate_username_rejects_33_chars` in `tests/users/test_validation.py` asserts `validate_username("a" * 33)` raises `ValueError`.
- **Imitate:** `src/users/email_validation.py` — raise `ValueError` with a plain message, same style.
- **Requirements:**
  1. `validate_username("a" * 32)` returns `None` without error.
  2. `validate_username("a" * 33)` raises `ValueError`.
- **Constraints and non-goals:** Validation only; no change to the stored data.
- **Out of scope:**
  - Changing the API error mapping.
  - Changing the DB column length.
- **Verify:** `pytest tests/users/test_validation.py -q`
- **Dependencies:** none
```
