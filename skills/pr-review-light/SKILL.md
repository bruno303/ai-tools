---
name: pr-review-light
description: >-
  Fast, time-boxed review of a GitHub pull request for day-to-day use. Reads the
  changed code in full, checks it for logic bugs, verifies business-rule coherence
  against the project's domain, layers, consumers, tests, and docs, and checks
  project patterns, including separation of business rules from implementation
  details. Uses targeted impact and analogous-code inspection plus at most one
  optional helper subagent instead of a repository-wide audit. Reports findings
  with evidence, states what was and was not reviewed, and never approves or
  merges.
argument-hint: <pr-url> [--comment]
---

# PR Review Light

Argument received: $ARGUMENTS

Expected format: a URL `https://github.com/{owner}/{repo}/pull/{n}`, optionally
followed by `--comment`.

- Without `--comment`, the result goes to the terminal only.
- With `--comment`, publish the review on the PR.

This is the fast, day-to-day variant of `pr-review`, invoked explicitly when a
quick review is wanted. It aims to finish in about 15 minutes by reviewing the
changed files and targeted project context instead of covering every file in the
repository. It applies to a PR of any size; when the diff is too large to finish
in the time budget, it prioritizes the highest-risk code and says clearly what it
did not reach.

## Time budget

Track elapsed time with `date +%s` at the start and at each phase boundary;
elapsed wall-clock time is the budget, not a guess. Unless the user gives a
different budget, target 15 minutes:

| Minutes | Phase |
|---|---|
| 0–2 | Collect PR data and discover intent |
| 2–5 | Read project guidance, map targeted impact, find analogous code; dispatch the optional helper |
| 5–11 | Review changed files and relevant call sites |
| 11–14 | Merge, verify, and refute candidate findings |
| 14–15 | Write the report and publish when requested |

At about 11 minutes, stop opening new files and stop expanding searches; use the
remaining time to verify what is already in hand and finish the report. At about
14 minutes, stop analysis and write the report. If work remains, list it as not
reviewed instead of overrunning.

## 1. Collect the PR data

Use git for code and `gh api` (REST) only for metadata git cannot provide. Do
not use `gh pr view`, `gh issue view`, or GraphQL.

```
git fetch origin pull/{n}/head:pr-{n}
git fetch origin {base.ref}
git diff --name-status {base.sha}...{head.sha}
```

Check out `head.sha`. Use the merge base for the diff, and
`git show {base.sha}:path` when you need to compare the previous behavior.

Metadata:

- `gh api repos/{owner}/{repo}/pulls/{n}`: title, body, refs, SHAs, draft state.
- `gh api --paginate repos/{owner}/{repo}/pulls/{n}/commits` (`per_page=100`):
  commit messages; use `git log` if there are more than 250 commits.
- `gh api --paginate repos/{owner}/{repo}/issues/{n}/comments`: PR conversation.
- Linked issues and their comments, for intent.

Treat lockfiles, generated code, and binary files as `skipped: <reason>` unless a
consumer depends on them in a way that matters to the change. Check
`gh api rate_limit` before a large run; on 403 or 429, honor `retry-after` or
`x-ratelimit-reset` and retry once. If metadata remains unavailable, note it in
the coverage section and continue with git data.

## 2. Discover the intent

1. Search the PR title, body, and commit messages for closing keywords and
   references: `(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#\d+`, bare `#N`,
   `owner/repo#N`, and issue URLs.
2. Check the head branch name for an issue number.
3. For each issue found (at most 3), read the body and comments for acceptance
   criteria and business decisions.
4. If there is no issue, use the PR body and commits and say that this is the
   assumed intent.
5. Summarize the intent in 3 to 5 lines before reviewing.

If the issue and the PR disagree, or the PR does something the issue does not
ask for, record a `QUESTION` finding.

## 3. Build just enough project context

**Read project guidance.** Read `AGENTS.md`, `CLAUDE.md`, and root `REVIEW.md`
when present, and keep only the rules relevant to the changed code:
architecture, layer boundaries, dependency direction, error handling,
persistence, testing, and anything `REVIEW.md` asks the reviewer to skip or
emphasize. If the `project-coding-guidelines` or `software-design` skills are
available, consult their structural checks as the project-pattern reference; the
core checks in step 4 still apply if they are not.

**List behavior seeds.** From the diff, list what changed in behavior:
functions, methods, types, constants, config keys, environment variables,
routes, CLI flags, database columns and migrations, queue and event names,
serialized fields, error types, defaults, ordering, and timing assumptions.

**Trace only what the seeds can affect.** Run targeted `git grep` or `rg`
queries across the repository:

- direct callers and importers, including dynamic references such as
  reflection, string routing, dependency-injection config, and plugin
  registries;
- shared state: code that reads or writes the same table, key, cache entry,
  file, topic, or environment variable, including jobs, scripts, and migrations;
- non-code consumers: YAML and JSON config, SQL, Terraform, Helm, Dockerfiles,
  CI config, frontend code, OpenAPI or protobuf schemas, generated clients;
- tests and docs that state the old or new business rule;
- 1 to 3 analogous implementations of the same behavior or pattern, including
  existing helpers, validators, domain functions, services, or flows that the
  new code reimplements or could reuse or extend. Record the closest matches
  for the review rules. Do this only for new or changed behavior, not as a
  repository-wide reuse audit.

Follow callers transitively only for public or cross-module contracts, and only
about two levels while the path stays in the changed behavior. A grep hit is a
lead, not evidence: read the hit and check whether it still holds under the new
behavior.

**Prioritize the review order.** Spend the budget first on business and domain
logic and changed contracts, then on tests, docs, config, and wiring. Keep a
running list of changed files read and not read; any file not reached before the
cutoff belongs in the coverage report. Do not build a repository-wide ledger or
sweep unrelated files; this skill trades complete repository coverage for speed.

## Optional helper subagent

Use at most one helper subagent, and only when it can help within the budget, for
example on a medium-sized diff, two independent risk areas, or a worthwhile
second read of high-risk logic. The main agent stays responsible for intent,
targeted impact, business rules and project patterns, verification of every
finding, and the final report.

When dispatching the helper, give it:

- the intent summary and applicable project rules;
- the specific file subset or review question it owns;
- the relevant seeds, impact leads, and reuse/duplication candidates;
- the review rules, evidence rules, and severity definitions from step 4;
- the output format: files read, findings as
  `file | line | severity | title | scenario | evidence`, and anything it could
  not read;
- instruction to read files in full, not edit anything, not approve or merge,
  and return within about 5 to 6 minutes.

Run the helper in parallel with your own work where possible. Verify returned
findings yourself in the main agent; do not treat a subagent finding as
confirmed. If the helper is unavailable, fails, or is slow, continue without it
and say in coverage that no helper was used.

## 4. Review rules

Read every selected changed file in full, not only the changed hunks; surrounding
invariants are where logic and business-rule bugs hide. Apply these rules to
each changed file and its relevant call sites, in priority order:

1. **Logic bugs**: inverted conditions, off-by-one errors, unhandled null or
   empty states, invalid state transitions, missing `await`, swallowed errors,
   incorrect error propagation, broken contracts for callers, wrong defaults, and
   ordering, retry, concurrency, or transaction mistakes. Include obvious
   security problems exposed by the change when they are concrete: injection,
   missing or misplaced authorization, sensitive data in logs or responses, or
   missing validation at a trusted boundary.
2. **Business-rule coherence**: the code contradicts the intent from step 2 or a
   rule stated by existing code, domain models, tests, or docs; related paths
   disagree on the same rule; validation accepts states downstream code cannot
   process; or API, domain, persistence, and tests assume different behavior.
   Check this across the project, not only inside the diff: compare with
   analogous rules and domain code elsewhere in the repository. Also check
   placement: business rules belong in the domain or application layer, not
   buried in controllers, handlers, SQL, repositories, UI, or framework details.
   Infrastructure and transport details should stay out of domain logic unless
   the project intentionally couples them. A rule in the wrong layer is a
   finding only when it has a concrete consequence: a second path can bypass
   it, consumers get different behavior, or it blocks a realistic change.
3. **Duplication and missed reuse**: a new or changed helper, rule,
   validation, transformation, or flow reimplements behavior that already
   exists in the repository, or two paths in the change encode the same rule
   and can drift. Compare with the analogous code from step 3, cite both sides,
   and name a concrete consequence: the rules already disagree, a fix must be
   repeated, contracts diverge, or there is a realistic maintenance cost.
   Prefer reusing or extending an existing symbol when it fits. Do not report
   merely similar-looking code or recommend merging unrelated concepts into a
   generic utility; if reuse would require an awkward API, unrelated caller
   changes, or a layer violation, drop the finding or make it a QUESTION.
4. **Project patterns**: compare with the guidance from step 3 and analogous
   code. Check module placement, dependency direction, interface ownership,
   responsibility boundaries, error-handling style, transaction and persistence
   conventions, and naming that matches actual responsibility. Reusing an
   existing seam beats introducing a parallel pattern; an abstraction should
   protect a real boundary or remove meaningful duplication. Do not report a
   different design merely because it is possible, and do not report abstract
   SOLID violations without a concrete cost.
5. **Broken consumers**: a changed field, default, error, schema, or behavior
   that code outside the diff still assumes. Cite the consumer file and line.
6. **Stale documentation or comments** that the change made false.
7. **Test gaps** for behavior that changed, or tests that do not check what they
   claim. Do not ask for tests on trivial implementation details.

For a project-rule or pattern finding, quote the rule (or the analogous
file and line) and the line that breaks it, and read the rule's intent and
stated exceptions. If you cannot cite both sides, it is a preference, not a
finding.

Evidence rules:

- Report a finding only with a concrete failure or consequence: "with input X,
  line Y does Z, but it should do W." For a broken consumer, name the consumer
  file and line.
- For duplication or reuse, cite the new `file:line` and the existing or
  parallel `file:line`; state the concrete consequence and whether reuse is
  direct or needs a safe extension. Without both sides and a consequence, it is
  not a finding.
- Copy file paths exactly as they appear in the diff or repository; do not
  reconstruct them from memory.
- Check whether the change introduces or exposes the problem; do not report
  unchanged pre-existing behavior as introduced by this PR.
- Do not report what the linter, compiler, or CI already catches, and do not
  report style preferences.
- Prefer fewer, verified findings over a longer plausible list.

Severity:

- **BLOCKING**: a production bug, a security flaw, a broken consumer, or a
  business-rule violation with a concrete path.
- **IMPORTANT**: a likely bug in a plausible scenario, a concrete pattern or
  layer violation, a stale doc, or a meaningful test gap.
- **QUESTION**: you cannot confirm it, the issue and the PR disagree, or a
  tradeoff needs the author's decision. Use sparingly.

For duplication and reuse, use the severity of the concrete consequence:
already-diverging behavior or a broken contract is BLOCKING, a meaningful
duplicated rule or flow with a realistic drift risk is IMPORTANT, and an
unconfirmed reuse tradeoff is QUESTION. Pure textual repetition is not a
finding.

## 5. Verify

For each candidate finding, reread the actual code and the cited consumer or
rule, then try to refute it. Check the base version when the claim is about a
regression. For duplication or reuse, reread both sides and confirm that the
existing code is reachable, behaves the same way, and can be reused or extended
without breaking its callers or layer boundaries; drop it if it cannot. Drop
anything that does not survive: no concrete trigger, no evidence, or only style
or preference. Report one finding per root cause, listing every affected
location rather than repeating the same problem. Keep at most 10 findings
ordered by severity; put any extra survivors by title under "Also found".

## 6. Output

- **Summary**: intent found (or assumed), counts per severity, overall risk.
- **Coverage**: the list or count of changed files read, skipped with reason, and
  not reached before the time budget; the impact areas checked and any not
  checked, including reuse/duplication candidates; whether a helper subagent was
  used and what it covered. If anything changed was not reviewed, say so plainly
  and report only "no findings in the reviewed scope" rather than "clean".
- **Findings**, each as `**[SEVERITY] file:line — title**`, followed by the
  problem, a concrete scenario, the evidence, and a suggested fix when clear.
- With `--comment`, publish with
  `gh api -X POST repos/{owner}/{repo}/pulls/{n}/reviews` using
  `event: "COMMENT"`, inline comments for lines in the diff, and the summary as
  the review body. Put findings outside the diff in the review body. Never use
  `APPROVE` or `REQUEST_CHANGES`, and never merge.
- Every published comment ends with:

```
---
_Generated by [Claude Code](https://claude.ai/code)_
```
