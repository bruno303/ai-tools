---
name: code-review-large
description: >-
  Review a change too large for one pass: more than ~40 files or ~3000 changed
  lines, a diff the hosting API refuses (GitHub: more than 300 files), or a
  refactor mixed with behaviour changes. Triages by risk, reviews in shards, and
  reports what was and was not read. For small changes use `code-review`.
---

# Code Review (large changes)

A large review fails when it looks complete but most of the change was never read.
This skill makes coverage visible and spends review effort where a missed bug costs
the most. Apply the finding standard of `code-review` (severity, evidence, finding
format, scope, `REVIEW.md` filters) to every shard. Do not relax it.

## Rules

1. Report coverage honestly. Every file is reviewed, skimmed, mechanically checked,
   or not reviewed. A sample says so.
2. Take project rules from the base: `git show <base>:AGENTS.md` (and `CLAUDE.md`,
   `REVIEW.md`). If the change edits them, review the edit.
3. Do not comment, approve, push or edit tracked files. Build output in a throwaway
   worktree is fine.
4. Report only what a quoted line or a check result supports. Anything else goes to
   Observations.

## 1. Get the change

- Metadata: `gh api repos/OWNER/REPO/pulls/N`, its commits at `.../pulls/N/commits`,
  and existing review comments at `.../pulls/N/comments`. Do not use `gh pr view` or
  `gh pr diff` on a large PR: the first is GraphQL, the second stops at 300 files.
- Content: `git fetch origin pull/N/head:review-N`, then a worktree of that ref in the
  scratchpad. Ask before the first fetch unless the user already allowed it. If the
  content cannot be fetched, stop after triage and say so. Do not review from file names.
- Note what the author already raised or resolved, so you do not repeat it.

## 2. Triage

```bash
python3 -I <skill-dir>/scripts/triage.py --pr N --repo OWNER/REPO --summary --out <scratch>/triage.json
python3 -I <skill-dir>/scripts/triage.py --base <base> --head <head> --summary --out <scratch>/triage.json
```

Use one of the two. The script reads metadata only and returns tiers, shards, removed
code and tests, and changed agent-instruction files.

| Tier | Treatment |
|---|---|
| `deep` | sensitive, stateful, large or deleted source: 3 finders per shard |
| `standard` | ordinary source and tests: 1 finder per shard |
| `skim` | low risk: red-flag pass only |
| `docs` | not read as code; checked by the claims step |
| `skip` | generated files and lock files: confirm by regeneration, not by reading |

Triage uses paths and sizes, not meaning. Before you trust it, skim the largest files
in each lower tier, and record every tier change in the report. Show the user the
shard plan and the estimated agent runs.

## 3. Mechanical checks

Run the repository's own checks on the head, and on the base for behaviour claims,
with `run-verification`: tests, lint, types, build. Add these when the change touches
them: a grep for names the change removed, an API contract diff, migrations from an
empty database, an image build, and `gitleaks` over the commit range.

Each check is `passed`, `failed` or `not run`, with a reason. `check_tools.py --repo
<worktree>` lists the tools that are missing and how to install them.

- Ask before installing anything. Never use `sudo` or `curl | sh`.
- Project dependencies run the PR's own code (npm lifecycle scripts, Python build
  backends). Say so when you ask. Prefer `npm ci --ignore-scripts`.
- A declined or failed install is `not run`, with the reason. Do not work around a
  private registry.

## 4. Intent and claims

List the claims in the description, the cited design records and the commit messages.
Check each against the code. `refactor` commits should keep behaviour; `feat`, `fix`
and `perf` change it, so review them as behaviour changes. A claim the code
contradicts is a coherence finding.

## 5. Shard review

Dispatch one subagent per shard, in parallel. If subagents are not available, run the
shards yourself, one at a time, with the same brief. Give each subagent:

- its file list, the worktree and base paths, and the purpose of the change;
- the base's project rules that apply to those files;
- the claims that touch those files;
- an instruction to read outside its shard (callers, consumers, contracts) and to
  return candidates only: location, claim, evidence, failure path, scope. It assigns
  no severity.

`deep` shards get three finders, each with one focus: correctness and reliability;
security and every removed guard, check or test (what it protected, and what replaces
it); contracts and tests. `skim` shards get a red-flag pass for debug leftovers,
secrets and files that do not fit the purpose.

A file is reviewed only if its finder lists it as read. Any other file in the shard
goes into the report as "not reviewed".

## 6. Cross-cutting pass

Read across shard seams. Check: a symbol changed in one shard and used in another or
outside the diff; one rule implemented twice and changed in only one place; each
removed protection in `removed_code` and `removed_tests`, and what now does its job;
content moved or renamed; a commit that fixes a bug introduced earlier in the same PR.

## 7. Verify

Merge duplicate candidates. Then:

- Likely Critical or High, or touching auth, persistence or wire compatibility: three
  verifiers. One confirms, one tries to refute, one reproduces. Keep the finding on 2
  of 3 confirmations.
- Likely Medium: one verifier. Keep it if it confirms.
- Likely Low: report as an observation, without verification.

A verifier gets the claim, the location, the failure path and the worktree. It does not
get the finder's reasoning or the other verdicts. Count verifier runs in the plan. Ask
before the total passes about 40 agent runs.

## 8. Report

Write the report in plain words, short sentences, the point first. Sections, in order:

1. **Verdict and counts.** One of: Approve, Approve with minor concerns, Changes
   requested, Major redesign required. Write `Incomplete` and name the gap when a `deep`
   shard or a check guarding a `deep` area did not run. Never approve in that case.
2. **Coverage.** A table: tier, files, lines, how reviewed, how many reviewed. Then the
   "Not reviewed" list, with reasons, and every tier change.
3. **Findings.** Highest severity first. Use the `code-review` finding format. Put
   pre-existing findings in their own group.
4. **Decisions to confirm.** Deliberate choices that lower a protection or change a
   contract. They are not defects; a person decides.
5. **Observations.** Latent risks and unverified items, with no severity.
6. **Checks run.** Each check with its result, including the ones not run.
7. **Not verified.** What the author left unverified, and what you could not run.

## Re-reviews

Keep a ledger (id, file, status, reason) in the scratchpad, not in the repository. On
the next round, review only the new commits and the code they touch. Do not repeat a
finding the author resolved with a reason. If the same mistake appears more than once,
report it as one class and list every occurrence.

## Limits

- Triage is by path and size. A critical file with a plain name can land in a lower tier.
- Verifiers from one model are not independent. The checks are stronger evidence.
- This skill does not approve, comment on or merge the pull request.
