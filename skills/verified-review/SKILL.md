---
name: verified-review
description: >-
  Review a branch, PR, or uncommitted change for bugs, business-rule compliance,
  unhandled corner cases, duplication, and project patterns, then have one
  independent skeptic on a different model try to refute every finding. Use when
  the user asks for a verified or deep review of a change. For a quick pass use
  pr-review-light; for repository-wide coverage use pr-review.
argument-hint: <pr-url | base-ref> --skeptic <model-or-profile> [--spec <path-or-issue>] [--comment]
---

# Verified Review

Finders look for problems on separate axes. One skeptic, on a different model,
tries to refute what they found. Only what survives is reported as a finding.

Hard limits: at most 3 finders, 1 skeptic, 1 round. No voting, no second skeptic,
no fixes. Never approve, request changes, or merge.

## Models

- **Finders** use the current session's model. Dispatch a general-purpose subagent
  with no model override. Do not use a named profile that sets its own model.
- **Skeptic** uses the model or profile the user passes in `--skeptic`, or names in
  the request. If none was given, ask for it once, before step 1. Never pick a
  model yourself, and never guess or correct a model ID.

Resolve the skeptic before dispatching any finder, using the first option that works:

1. The value names an agent profile: dispatch that profile.
2. The subagent tool accepts a model: pass the value there.
3. The harness has a headless command that accepts a model, such as
   `opencode run --model <model>` or `claude -p --model <model>`: run the skeptic
   through it from the repository root. Paste the contents of `rules.md` and
   `claims.md` into the prompt and give the git command for the diff, because that
   process may not be allowed to read `$RUN`. Do not add flags that bypass
   permissions.

If none works, stop and tell the user. Do not fall back silently to the session
model. If the user chooses to continue with it, or passes the same model as the
session, say in the report that verification was not independent.

## 1. Pin the change

- PR URL: fetch `pull/{n}/head` and the base ref with git. Use `gh api` only for
  title, body, comments, and linked issues.
- Base ref: diff from the merge base, plus uncommitted and untracked files.
- No argument: use the default branch as base and say so.

Record `BASE` (merge base) and `HEAD`. Stop if a ref does not resolve or the diff
is empty. Skip binaries, lockfiles, and generated files, and list them as skipped.

Create a temporary directory outside the repository for the files below. Call it
`$RUN`. Write the full diff to `$RUN/change.diff`.

## 2. Write the rules

Look for the intended behavior in this order: `--spec`, linked issues, PR body, a
matching file in `docs/` or `specs/`, commit messages.

Write `$RUN/rules.md`, one rule per line:

`R1 | <rule> | STATED or INFERRED | <source: issue, file:line, or quote>`

- `STATED`: a requirement, doc, or existing test says it.
- `INFERRED`: you deduced it from code or commit messages.
- Do not turn the behavior of the new code into a rule. That makes the review
  circular.
- If two sources conflict, keep both and mark the conflict as a question.

If there is no `STATED` rule, continue, and say at the top of the report that
business-rule compliance could not be confirmed.

## 3. Write the context

Write `$RUN/context.md`, short, with paths and lines rather than pasted code:

- relevant rules from `AGENTS.md`, `CLAUDE.md`, and root `REVIEW.md`;
- behavior that changed: symbols, contracts, config, schema, defaults, errors;
- direct consumers of that behavior, including config, SQL, and dynamic references;
- 1 to 3 existing implementations similar to each new helper, rule, or flow.

Use targeted searches. Do not survey the whole repository.

## 4. Dispatch the finders

Read `references/finder_prompts.md`.

| Change | Finders |
|---|---|
| Up to about 150 changed lines, one module | 1, covering all three axes |
| Anything larger | 3 in parallel: Correctness, Business rules, Design |

For a change too large for a finder to read in full, tell each finder to order
files by risk and to list what it did not read. Do not add finders.

Finders run on the session's model, as described in Models.

## 5. Filter

Do this yourself, without a subagent:

1. Drop candidates with no `file:line`, no trigger, or no consequence.
2. Drop what a linter, compiler, or CI already reports, and pure style.
3. Drop problems that exist unchanged in `BASE`, unless the change exposes them.
4. Merge candidates with the same root cause and keep every location.

If nothing is left, skip step 6.

Write `$RUN/claims.md`. Each claim holds only:

`C1 | file:line | trigger | claimed consequence | rule or parallel code cited`

Leave out severity, the finder's name, its reasoning, and how many finders
reported it. Those details push the skeptic toward agreeing.

## 6. Dispatch the skeptic

Read `references/skeptic_prompt.md`. Dispatch one fresh skeptic with all claims in
one batch, using the model and method resolved in Models. If the run fails, retry
once, then mark every claim `UNCERTAIN` and report the error.

## 7. Decide

| Verdict | Action |
|---|---|
| `REPRODUCED` | Report as a finding |
| `CONFIRMED` | Reread the cited path yourself, then report |
| `REFUTED` | Drop if the cited evidence holds when you read it; otherwise make it a question |
| `UNCERTAIN` | Report as a question, never as a bug |

A claim without a verdict is `UNCERTAIN`. Do not send claims back for another
round.

A violation of an `INFERRED` rule is a question unless it also causes a concrete
bug.

Severity comes last:

- **BLOCKING**: production bug, security flaw, broken consumer, or violated
  `STATED` rule.
- **IMPORTANT**: plausible bug, duplicated rule that can realistically drift, or
  a meaningful gap in tests for changed behavior.

## 8. Report

Write in the user's language:

1. **Summary**: intent, counts, the skeptic model used, and any warning.
2. **Findings**: at most 10, by severity. Each has `file:line`, trigger,
   consequence, evidence with its verdict, and a suggested fix when clear.
3. **Business rules**: the table rule | code | test | status. Status is `met`,
   `violated`, `partial`, `missing`, or `not verified`.
4. **Questions**: uncertain claims and conflicting rules.
5. **Coverage**: files not read, checks not run, and the number of refuted claims
   with a one-line reason for each.

No findings is a valid result. Say "no findings in the reviewed scope", not
"clean".

With `--comment`, post one PR review with `event: "COMMENT"`: inline comments for
findings on diff lines, everything else in the body. Without it, post nothing.

Remove `$RUN` and any worktree created during the review.
