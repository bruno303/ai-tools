---
name: pr-review
description: >-
  Review a GitHub pull request from its URL, looking at the whole project and
  not only the diff. Discover the linked issue and the PR's intent on its own,
  trace the impact of changed symbols into callers, shared state, tests, docs,
  and contracts that were not touched, then look for logic bugs, security
  problems, business-rule conflicts, and stale documentation. Use when the user
  asks to review a PR or passes a PR link. Reports only evidence-backed
  findings, states what it could not cover, and never approves or merges.
argument-hint: <pr-url> [--comment]
---

# PR Review

Argument received: $ARGUMENTS

Expected format: a URL `https://github.com/{owner}/{repo}/pull/{n}`, optionally
followed by `--comment`.

- Without `--comment`, the result goes to the terminal only.
- With `--comment`, publish the review on the PR.

The diff is the starting point, not the boundary. A change can break code that
was never edited: a caller that relies on the old return value, a job that reads
the same table, a doc that describes the old behavior, a test that now passes
for the wrong reason. Your job is to find those.

## 1. Collect the data

Use the cheapest source that gives you what you need, and do not stop at the
first limit you hit.

**Git first, for code.** Fetch the code locally and read it with git and the
filesystem:

```
git fetch origin pull/{n}/head:pr-{n}
git fetch origin {base.ref}
git diff --name-status {base.sha}...{head.sha}
```

Use the merge base for the diff. Read full files at `head.sha`, and read the
base versions with `git show {base.sha}:path` when you need to compare behavior.

**API for metadata only.** Use `gh api` (REST) for what git does not hold:

- `gh api repos/{owner}/{repo}/pulls/{n}`: title, body, base and head refs, SHAs,
  draft state.
- `gh api --paginate repos/{owner}/{repo}/pulls/{n}/commits`: commit messages.
  Use `per_page=100`. Note that the endpoint returns at most 250 commits; if
  there are more, use git log.
- `gh api --paginate repos/{owner}/{repo}/issues/{n}/comments`: PR conversation.
- Issues and their comments, for the intent (step 2).

Use `gh api` only for what git cannot provide. Do not use `gh pr view`,
`gh issue view`, or GraphQL.

**Limits and backoff.** REST calls are rate-limited. Check the budget with
`gh api rate_limit` before a large run. On a 403 or 429, read `retry-after` or
`x-ratelimit-reset`, wait, and retry. Do not loop. If the budget runs out,
record that in the coverage report and continue with what you have. The
files endpoint returns at most 3000 files and omits `patch` for large files,
so git diff is the reliable source for changed files.

**Ledger first.** Before reviewing, write a ledger with one row per file in
`git diff --name-status`. Each row gets a status: `reviewed`, `reviewed: no
issues`, or `skipped: <reason>`. The only valid skip reasons are lockfiles,
generated code, and binary files. Ranking by risk decides the order of review,
never whether a file is reviewed. A PR with 500 changed files gets 500 rows.

**Big PRs.** Split the changed files into chunks by module, each small enough
to read in full with the context it needs. Review every chunk completely. When
subagents are available and the user asked for them, give each chunk its own
subagent. Then run a cross-chunk pass over the impact set from step 3, because
breakage often crosses chunk boundaries.

## 2. Discover the intent

1. Search the PR body, the commit messages, and the title for closing keywords
   and references: `(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#\d+`, bare `#N`,
   `owner/repo#N`, and issue URLs.
2. Check the head branch name for an issue number (`feat/123-...`).
3. For each issue found (at most 3), read the body and the comments. Look for
   acceptance criteria and business decisions. Decisions often sit in comments.
4. If the issue is an epic or has a referenced parent, read one level up, no
   further.
5. If there is no issue, use the PR body and the commit messages, and state that
   assumption at the top of the review.
6. Summarize the intent in 3 to 5 lines before reviewing.

If the issue and the PR disagree, or the PR does something the issue does not
ask for, record a **QUESTION** finding for the author.

## 3. Map the impact across the project

Start from the changed symbols, then follow them through the whole repository.

**Seeds.** From the diff, list what actually changed in behavior: functions,
methods, types, constants, config keys, environment variables, routes, CLI
flags, database columns and migrations, queue and event names, serialized
field names, error types, default values, and ordering or timing assumptions.

**Expansion.** For each seed, search the whole repository, not only the changed
files:

- Callers and importers, with `git grep` or `rg`, including dynamic references
  (reflection, string-based routing, dependency-injection config, plugin
  registries).
- Shared state: anything that reads or writes the same table, key, cache entry,
  file, topic, or environment variable, including jobs, scripts, and
  migrations.
- Non-code consumers: YAML, JSON, SQL, Terraform, Helm, Dockerfiles, CI config,
  frontend code, OpenAPI or protobuf schemas, and generated clients. A changed
  field name often breaks one of them silently.
- Tests that exercise the seeds, and tests that should exist but do not.
- Docs, READMEs, `CHANGELOG`, and comments that describe the old or the new
  behavior.

Follow transitive callers only for public or cross-module contracts, and only
up to about three levels. Stop when the path leaves the changed behavior.

**Impact set.** Write it down as a short list: each seed, where it is used
outside the diff, and what the consumer assumes. This list is what the review in
step 4 checks.

Read the files in the impact set. A grep hit is a lead, not evidence. Open the
call site and check whether it still holds under the new behavior.

## 4. Review

A review with zero findings is reported as clean only when the ledger shows
every non-skipped file as reviewed and the impact set was checked. Otherwise
report "no findings in the parts reviewed" and list what was not reviewed.

Look for, in priority order:

1. **Logic bugs**: inverted conditions, off-by-one errors, unhandled null,
   invalid states, missing `await`, swallowed errors, and broken contracts for
   callers, including callers outside the diff.
2. **Security**: injection, authorization missing or in the wrong place,
   sensitive data in logs or responses, missing input validation, and changed
   trust boundaries.
3. **Business rules**: the code contradicts the intent from step 2 or a rule
   that existing code, tests, or docs state.
4. **Broken consumers**: a changed field, default, error, or schema that
   something outside the diff still assumes. Cite the consumer.
5. **Documentation** that the change made false.
6. **Behavior changes without tests**, or tests that do not check what they
   claim to check.

Evidence rules:

- Report a finding only if you can describe a concrete scenario: "with input X,
  line Y does Z, but it should do W". For a broken consumer, name the consumer
  file and line.
- Do not report what the linter, the compiler, or CI already catches.
- Do not report style.
- Skip lockfiles, generated code, and binary files, unless a consumer depends
  on them.

Severity:

- **BLOCKING**: a bug in production, a security flaw, a broken consumer, or a
  business-rule violation.
- **IMPORTANT**: a likely bug in a plausible scenario, or a doc that is now
  false.
- **QUESTION**: you cannot confirm it, or the issue and the PR disagree. Use
  sparingly.

## 5. Verify

For each finding, reread the actual code, including the consumer, and try to
refute it. Drop any finding that does not survive.

Analysis is not capped. Only the report is: keep at most 10 findings, ordered by
severity. If more survive, list the rest by title under "Also found".

## 6. Output

- **Summary**: the intent you found, the issues you used (or that none existed),
  the count per severity, and the overall risk.
- **Coverage**: the ledger counts (reviewed, reviewed with no issues, skipped
  with reason, not reached), then the impact areas you inspected and the ones
  you did not reach (for example, a service you could not check or a rate-limit
  stop). Say it plainly; the reader needs to know what the review did not see.
- **Findings**, each in this form: `**[SEVERITY] file:line — title**`, followed
  by the problem, the scenario, the evidence, and a suggested fix when it is
  clear.
- With `--comment`, publish with
  `gh api -X POST repos/{owner}/{repo}/pulls/{n}/reviews`, using
  `event: "COMMENT"`, inline comments for lines that are in the diff, and the
  summary as the review body. Never use `APPROVE` or `REQUEST_CHANGES`, and
  never merge.
- Findings outside the diff, including broken consumers, go in the review body,
  not as inline comments.
- Every published comment ends with:

```
---
_Generated by [Claude Code](https://claude.ai/code)_
```
