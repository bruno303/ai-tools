---
name: code-review-large
description: >-
  Review a change too large for one pass: a pull request with more than ~40 files
  or ~3000 changed lines, one the hosting diff API refuses (GitHub rejects more
  than 300 files), many commits, a refactor mixed with behaviour changes, or any
  large change touching authentication, migrations, deploy or wire contracts.
  Triages by risk, shards the review across subagents, runs mechanical checks,
  verifies findings independently and reports exactly what was and was not
  covered. For small changes use `code-review` instead.
---

# Code Review (large changes)

A large review fails in a specific way: it looks complete while most of the change
was never read. This skill exists to make coverage explicit and to spend the review
budget where a missed bug costs the most.

It orchestrates. The severity scale, evidence grades, finding format, verdict and
writing style are in `references/review-contract.md`, which mirrors the `code-review`
skill. Apply it to every shard and do not relax it.

## Rules that hold for the whole run

1. **Never claim coverage you do not have.** Every file ends in the report as
   reviewed, skimmed, mechanically checked, or not reviewed. A review that read a
   sample must say so.
2. **Deterministic before judgment.** Run the triage script and the mechanical
   checks before any model reading. They are cheap and produce `Reproduced` evidence.
3. **Rules come from the base, not the head.** Read `AGENTS.md`, `CLAUDE.md` and
   `REVIEW.md` with `git show <base>:<path>`. If the change edits them (the triage
   lists `agent_instruction_files`), review that edit as a finding target and do
   not let the new text excuse the code that depends on it.
4. **Read-only.** Do not post comments, approve, push or edit the repository.
   Publishing is a separate step the user asks for.
5. **Absence is evidence too.** "A guard was deleted and nothing replaces it" and
   "tests were removed and the new contract is uncovered" are valid findings. Their
   proof is the `Check` you ran (a grep, a test run), not a quoted line.

## Step 0. Acquire the change

Do not use `gh pr diff` for a large PR: it fails above 300 files.

- Metadata: `gh pr view N --json title,body,state,baseRefName,headRefName,commits,reviews`
  and the review threads from `gh api repos/OWNER/REPO/pulls/N/comments`.
  Read the description and any reading guide the author wrote; they are the
  intended behaviour and often the best map of the change.
- Content: use a worktree of the head. Fetching a ref and adding a worktree changes
  local state, so ask first unless the user already allowed it. Never switch the
  user's branch or touch their uncommitted work. If you cannot get content, say so
  and stop at triage; do not review from file names.
- Baseline: the merge-base with the target branch. For a merged PR, the merge
  commit's first parent.
- Existing review comments: note what is already raised or resolved so you do not
  repeat it. Treat the author's stated reasons as context, not as proof.

## Step 1. Triage and shard

```bash
python3 -I <skill-dir>/scripts/triage.py --pr N --summary --out /tmp/triage.json
python3 -I <skill-dir>/scripts/triage.py --base origin/main --head HEAD --summary --out /tmp/triage.json
```

The script reads metadata only (path, status, line counts), so the PR mode needs
no checkout. It returns tiers, shards, removed code and tests, behaviour and
breaking commits, and instruction files that changed. Tiers:

| Tier | Meaning | Treatment |
|---|---|---|
| `deep` | sensitive, stateful, large or deleted source | 3 finders per shard, one per dimension group |
| `standard` | ordinary source and tests | 1 finder per shard |
| `skim` | small or low-risk | 1 finder per batch, looking only for red flags |
| `docs` | markdown, seed data | not read as code; checked by the claims ledger (Step 3) |
| `skip` | generated, lock files, pure moves | verified by regeneration or `git diff -M`, not by reading |

The scoring is path-based and approximate. Adjust it when you know better (promote
a shard that holds the core algorithm, demote a vendored directory) and write the
reason down in the report. Show the user the plan: shards per tier, estimated
finder runs, and the checks you will run. If the estimate exceeds about 40 agent
runs, ask before spending it.

## Step 2. Mechanical pre-pass

### 2a. Check the tools, and offer to install what is missing

Run the check against the worktree of the head (project tools such as an import
contract checker exist only in the head's own lockfile, so the base can miss them):

```bash
python3 -I <skill-dir>/scripts/check_tools.py --repo <worktree>
```

It detects the stacks, finds each tool (project environment first, then `PATH`) and,
for the missing ones, prints what it is for, how this skill uses it, and the install
command that fits this machine's package manager. Show the user that table. Then:

- **Ask before installing, tool by tool or as one batch the user approves.** The
  script never installs. Do not install anything the user did not approve.
- **Project tools** (the repository's linter, import contracts, node dependencies)
  are installed with the repository's own mechanism **inside the worktree**
  (`poetry install --with dev`, `npm ci`), so versions match the lockfile. Never
  edit the repository's manifests to add a tool, and do not install a global version
  of a tool the project pins: the rules can differ.
- **Global tools** (`oasdiff`, `gitleaks`, `hadolint`, `actionlint`, `golangci-lint`)
  use the package manager the script chose. No `sudo` without an explicit yes, and
  no `curl | sh` installers.
- Installing project dependencies may need private registry credentials. If it
  fails for that reason, stop, report it, and record the tool as `not run`; do not
  work around the registry.
- A tool the user declines or that fails to install is `not run` in the report, with
  the reason. It is never a silent skip and never a finding.

### 2b. Run the checks

Use `run-verification` for the repository's own commands, on the head and, for
behaviour-preservation claims, on the base. Run what the stack offers and record
each as `passed`, `failed`, or `not run` with the reason:

- tests, lint, type check, build; coverage base versus head when available
- architecture or import-boundary checks the repository already has
- API contract diff (for example `oasdiff` on the OpenAPI documents) when an API changed
- migrations from an empty database and from the base schema, when any changed
- image or deploy build when Dockerfiles, entrypoints or compose files changed
- a `grep` for names the change removed or renamed, to find stale references and
  stale vocabulary in code and docs
- `gitleaks` over the commit range, and `hadolint` / `actionlint` on changed
  Dockerfiles and workflows, when installed

The exact commands and what each tool proves are in `check_tools.py`'s output.

Whatever the author listed as not verified, and whatever you could not run, goes
into the report's "Not verified" list. Do not turn it into a finding without a trigger.

## Step 3. Intent and claims ledger

Build a table of checkable claims from the description, the ADRs or RFC the change
cites, and the commit messages:

```
C01 | source: ADR 0006 | claim: reads go to the database on every request, no process cache | check: grep for caches in the read path | result: ...
```

Verify each against the code in the worktree. Classify commits by type: `refactor`
commits are expected to preserve behaviour (verify with tests and `git diff -M
--color-moved`); `feat`, `fix`, `perf` and any `!` commit are behaviour changes and
get a behaviour review. A claim the code contradicts is a coherence finding. A claim
that is only `proposed` and already shipped is a "decision to confirm", not a defect.

## Step 4. Shard review

Dispatch read-only subagents in parallel, in batches. Give each the brief in
`references/shard-brief.md`: its file list, the worktree and base paths, the
purpose of the change, the relevant repository guidance (from the base), and the
claims that touch its files. A finder needs repository access, not only a diff,
because it must follow callers and contracts outside its shard.

- `deep` shards get three finders, each with a different dimension group:
  1. correctness and reliability (concurrency, atomicity, idempotency, failure paths)
  2. security, trust boundaries and removed code (what each deleted guard, check
     or test defended, and what replaces it)
  3. feature coherence, contracts and tests (cross-shard agreement, wire and schema
     compatibility, coverage of changed and removed behaviour)
- `standard` shards get one finder covering all dimensions.
- `skim` batches look only for red flags: debug leftovers, secrets, accidental
  edits, and files that do not belong to the stated purpose.

Finders return candidates only (id, location, claim, quoted evidence or check,
failure path, scope). They do not assign severity.

## Step 5. Cross-cutting pass

One agent, or you, reads across shard seams, because the worst large-change bugs
live there:

- a symbol, schema or contract changed in one shard and consumed in another, or
  outside the diff (other services, the UI, generated clients)
- two implementations of one rule, possibly in different languages, changed
  differently
- the removed-code ledger (`removed_code` and `removed_tests` from triage): for each
  removal, what it protected and whether something now does
- renames and moves: content changed inside a move is easy to miss
- documentation and ADR drift against the code
- the order of the commits, if a bug was introduced and then fixed within the PR

## Step 6. Verify with a budget

Merge duplicates, then verify by severity potential:

| Candidate | Verifiers |
|---|---|
| likely Critical or High, or touching auth, persistence, wire compatibility | 3, each with a different stance (confirm it; try to refute it; reproduce it by running something) |
| likely Medium | 1 |
| likely Low | none; keep the 3 highest-impact and drop the rest |

A verifier gets the candidate's claim, location and failure path and read access to
the worktree. It does not get the finder's reasoning or the other verdicts. It
returns `CONFIRMED`, `REFUTED` or `UNSURE` with a quoted line or the result of a
check; a verdict without one counts as `UNSURE`. Keep a finding on 2 of 3
`CONFIRMED` (for a single verifier, on `CONFIRMED`). Record the split. Move a real
latent risk that fails verification to Observations.

## Step 7. Report

Use `references/report-template.md` and the writing style in
`references/review-contract.md`: plain words, short sentences, the point first. It
must contain, in this order: verdict and
count, the coverage table, findings, decisions to confirm, observations, the
claims ledger result, the mechanical checks, and what is not verified.

The verdict follows `references/review-contract.md`, with one added rule: if any `deep`
shard was not reviewed or any mechanical check that guards a `deep` area could not
run, do not choose **Approve**. Say the review is incomplete and name the gap.

## Re-reviews

Keep a findings ledger (id, file, claim, status, reason) in the scratchpad or at a
path the user names, never in the repository. On the next round, review the commits
since the recorded head plus code they affect, skip findings the author resolved
with a stated reason, and name a repeatable mistake as one class with every
occurrence.

## Limits of this skill

- Triage is by path and size, not by meaning. A critical algorithm in a plainly
  named file can land in a lower tier. Skim the largest files of each lower tier
  before you trust the tiers.
- Agents agree with themselves. Three verifiers from one model reduce false
  positives but do not make them independent; the mechanical checks are the
  stronger evidence.
- It does not decide to merge, approve or request changes on the PR itself.
