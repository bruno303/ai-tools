---
name: pr-review
description: >-
  Review a GitHub pull request from its URL, covering the whole repository and
  not only the diff. Starts from the diff, reads every changed file in full,
  indexes references to the changed symbols across the repository, and reads each
  dependent file, including consumers that were not edited and non-code consumers
  such as config, SQL, schemas, and generated clients. Large PRs are sharded across
  up to 5 subagents. Reports findings with evidence, states exactly what was read
  and what was not, and never approves or merges. Use when the user asks to review
  a PR or passes a PR link.
argument-hint: <pr-url> [--comment]
---

# PR Review

Argument received: $ARGUMENTS

Expected format: a URL `https://github.com/{owner}/{repo}/pull/{n}`, optionally
followed by `--comment`.

- Without `--comment`, the result goes to the terminal only.
- With `--comment`, publish the review on the PR.

This skill reads more code than a diff review, and reports coverage at the file
level. Its goal: every file in the repository is either read or proven unaffected
by an index query. Breakage in code that was not edited is the main thing it
looks for.

Use `gh api` (REST) only for metadata. Do not use `gh pr view`, `gh issue view`,
or GraphQL.

## 1. Collect the data

**Git first, for code.**

```
git fetch origin pull/{n}/head:pr-{n}
git fetch origin {base.ref}
git diff --name-status {base.sha}...{head.sha}
```

Check out `head.sha`. Read base versions with `git show {base.sha}:path` when
you need to compare behavior.

**API for metadata only.**

- `gh api repos/{owner}/{repo}/pulls/{n}`: title, body, refs, SHAs, draft state.
- `gh api --paginate repos/{owner}/{repo}/pulls/{n}/commits` (`per_page=100`):
  commit messages. The endpoint returns at most 250 commits; use git log beyond
  that.
- `gh api --paginate repos/{owner}/{repo}/issues/{n}/comments`: PR conversation.
- Linked issues and their comments, for intent (step 2).

**Limits and backoff.** Check `gh api rate_limit` before a large run. On a 403 or
429, honor `retry-after` or `x-ratelimit-reset`, wait, and retry. If the budget
runs out, record it in the coverage report and continue with what you have.

## 2. Discover the intent

1. Search the PR body, commit messages, and title for closing keywords and
   references: `(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#\d+`, bare `#N`,
   `owner/repo#N`, and issue URLs.
2. Check the head branch name for an issue number.
3. For each issue found (at most 3), read the body and comments for acceptance
   criteria and business decisions.
4. If there is no issue, use the PR body and commits, and state that assumption.
5. Summarize the intent in 3 to 5 lines.

If the issue and the PR disagree, or the PR does something the issue does not
ask for, record a **QUESTION** finding.

## 3. Build the ledger

Write a ledger before reviewing: one row per file in the whole repository, not
only the diff.

- **Changed files** (from `git diff --name-status`): status `to-read`.
- **All other tracked files**: status `unverified`, from `git ls-files`.

Each row ends with one of these statuses:

- `read`: the file was read in full, and it was checked.
- `unaffected: <query>`: an index query showed the file does not reference any
  seed symbol, contract, or shared state. Name the query.
- `skipped: <reason>`: only for binary files, and for lockfiles and generated
  code that no consumer depends on in a way the index can see. Name the reason.

A file never reaches the end of the run as `unverified`. If it does, the run is
incomplete, and the report says so.

## 4. Seed the impact

From the changed files, list what changed in behavior: functions, methods,
types, constants, config keys, environment variables, routes, CLI flags, database
columns and migrations, queue and event names, serialized field names, error
types, default values, ordering, and timing assumptions.

For each seed, build the reference index across the whole repository:

- Callers and importers, with `git grep` or `rg`, including dynamic references
  (reflection, string-based routing, dependency-injection config, plugin
  registries, reflection-driven serializers).
- Shared state: anything that reads or writes the same table, key, cache entry,
  file, topic, or environment variable, including jobs, scripts, and migrations.
- Non-code consumers: YAML, JSON, SQL, Terraform, Helm, Dockerfiles, CI config,
  frontend code, OpenAPI and protobuf schemas, generated clients.
- Tests that exercise the seeds, and docs, READMEs, and `CHANGELOG` that describe
  the old or new behavior.

Read every file in the index. Mark it `read`. A grep hit is a lead, not evidence:
open the call site and check whether it still holds under the new behavior.

Follow transitive callers of a seed while the path stays in the changed
behavior. For public or cross-module contracts, go up to about three levels.
Record each hop in the ledger.

**Reuse leads.** For each new or changed helper, rule, validation,
transformation, query, or flow, search for existing implementations of the same
behavior: shared utilities, domain functions, validators, mappers, services,
base classes, and analogous modules. Record the closest matches and the queries
used in the index. A reuse candidate is only a lead until step 8 confirms that
its semantics fit and that extending it would not break callers or layer
boundaries.

Write the index (seeds, consumers, hops, and reuse leads) to a file in the
scratchpad directory. Later steps read that file, so the index is built once.

## 5. Read the changed files

Read every file in the diff in full, not only the changed hunks. Mark each
`read`, and add any reuse leads found while reading to the index. Changed hunks
alone miss the surrounding invariants.

## 6. Sweep the rest of the repository

For files that are `unverified` after steps 4 and 5, run a cheap pass to decide
whether they relate to the change:

- Search for the changed module names, package paths, and contract identifiers.
- Search for the same names as strings, because dynamic references use strings.
- Check config, schema, and migration files by name, since they often refer to
  things by string.

A file that matches becomes `read` and goes through step 4. A file that does not
match gets `unaffected: <query>`. Any file the sweep cannot rule out and the
budget does not cover stays `unverified`, and the report lists it.

## 7. Shard and dispatch subagents

Run this step when the `read` set is too large for one agent to read in full.
Otherwise, review in the main agent and skip to step 8.

**Shards.** Group the `read` files by module. Files that change together or
depend on each other stay in one shard. Each shard stays under a fixed size of
lines to read; start around a few thousand lines and adjust after the first
measured run. Assign every file to exactly one shard, and record the shard in
the ledger.

**Dispatch.** Use `general-purpose` subagents. Run at most 5 at the same time:
send up to 5 Agent calls in one message, and when one finishes, start the next
shard. Continue until the queue is empty.

**Subagent prompt.** Each subagent receives, in its prompt:

- the intent summary from step 2;
- its shard's file list and the path to the index file;
- the seeds and consumers relevant to its shard;
- the reuse leads from step 4 that are relevant to its shard;
- the review rules from step 8 and the evidence rules;
- the output format below.

The subagent reads its files in full, does not edit or write files, and does
not approve or merge.

**Output format.** Each subagent returns two sections:

- `LEDGER`: one line per file in its shard, as `path | status | note`. Status is
  `read`, `unaffected`, or `skipped`. `unverified` is allowed only with a reason.
- `FINDINGS`: one line per finding, as
  `file | line | severity | title | scenario | evidence`.

**Merge (main agent).**

- Check that every shard returned, and that every file in it has a status. Retry
  a shard that failed or left files without status, once. Mark files still
  missing as `unverified`.
- Merge the findings. Combine findings that share the same root cause, even
  across shards, into one finding that lists every affected location; do not
  publish the same rule or problem once per file or per shard.
- Run the cross-shard pass in the main agent for impact hops that cross shard
  boundaries (step 4), and for reuse or duplication candidates that cross shard
  boundaries: compare the changed helpers, rules, and flows from each shard
  against each other and against the reuse leads from step 4.
- Verify each finding in step 9 in the main agent, not in the subagent that
  reported it.

**Cost.** Each subagent uses its own context, so total tokens grow with the
number of shards. The coverage section reports how many shards and subagents ran.

## 8. Review rules

Apply the rules below to every `read` file, in the main agent or in each shard's
subagent.

Look for, in priority order:

1. **Logic bugs**: inverted conditions, off-by-one errors, unhandled null,
   invalid states, missing `await`, swallowed errors, broken contracts for callers.
2. **Security**: injection, missing or misplaced authorization, sensitive data in
   logs or responses, missing input validation, changed trust boundaries.
3. **Business rules**: the code contradicts the intent from step 2, or a rule that
   code, tests, or docs state.
4. **Broken consumers**: a changed field, default, error, or schema that a
   consumer outside the diff still assumes. Cite the consumer file and line.
5. **Duplication and missed reuse**: a new or changed helper, rule,
   validation, transformation, query, or flow reimplements behavior that
   already exists in the repository, or two paths inside the change encode the
   same rule and can drift. Report it only when both sides can be cited and
   there is a concrete consequence: the paths already disagree, a fix or
   contract must be repeated, or the parallel implementations create a
   realistic divergence or maintenance cost. Prefer reusing or extending an
   existing symbol when its semantics fit and its callers and layer boundaries
   stay intact. Do not report merely similar-looking code or recommend merging
   unrelated concepts into a generic utility.
6. **Documentation** that the change made false.
7. **Behavior changes without tests**, or tests that do not check what they claim.

Evidence rules:

- Report a finding only with a concrete scenario: "with input X, line Y does Z,
  but it should do W". For a broken consumer, name the consumer file and line.
- For duplication or reuse, cite both sides (the new `file:line` and the
  existing or parallel `file:line`), state whether reuse is direct or needs a
  safe extension of an existing symbol, and name the concrete consequence. If
  reuse would require an awkward API, unrelated caller changes, or a layer
  violation, drop the finding or make it a QUESTION.
- Do not report what the linter, the compiler, or CI already catches. Do not
  report style.

Severity:

- **BLOCKING**: a production bug, a security flaw, a broken consumer, or a
  business-rule violation.
- **IMPORTANT**: a likely bug in a plausible scenario, or a doc that is now false.
- **QUESTION**: you cannot confirm it, or the issue and the PR disagree.

For duplication and reuse, map the severity to the concrete consequence:
already-diverging behavior or a broken contract is BLOCKING, a duplicated
domain rule or flow with a realistic drift risk is IMPORTANT, and an
unconfirmed reuse tradeoff is QUESTION. Pure textual repetition is not a
finding.

## 9. Verify

For each finding, reread the code, including the consumer, and try to refute it.
Drop what does not survive. For a duplication or reuse finding, reread both
sides and confirm that the existing code is reachable, behaves the same way, and
can be reused or extended without breaking its callers or layer boundaries; drop
it if it cannot.

Analysis is not capped. The report is: at most 10 findings, ordered by severity.
Report one finding per root cause, listing every affected location rather than
repeating the same problem. List the rest by title under "Also found".

## 10. Output

- **Summary**: intent found (or that none existed), counts per severity, overall
  risk.
- **Coverage**, from the ledger: the count of `read`, `unaffected`, `skipped`, and
  `unverified` files; the index queries that were run; the reuse comparisons
  that could not be checked; the hops that were not followed; and the number of
  shards and subagents used. If any file is `unverified`, say so first, and say
  the review is incomplete.
- **Findings**, each as `**[SEVERITY] file:line — title**`, with the problem, the
  scenario, the evidence, and a suggested fix when it is clear.
- With `--comment`, publish with
  `gh api -X POST repos/{owner}/{repo}/pulls/{n}/reviews`, `event: "COMMENT"`,
  inline comments for lines in the diff, and the summary as the review body.
  Findings outside the diff go in the review body. Never use `APPROVE` or
  `REQUEST_CHANGES`, and never merge.
- Every published comment ends with:

```
---
_Generated by [Claude Code](https://claude.ai/code)_
```
