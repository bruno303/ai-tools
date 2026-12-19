# Shard brief

Fill this in for each finder subagent. Keep it self-contained: the finder has none
of the orchestrator's context.

```
You are reviewing one shard of a large change. Read-only: do not edit, commit, or
post anything.

CHANGE
  purpose: <one or two sentences from the description / ADRs>
  worktree (head): <path>      baseline: <git ref or path>
  diff of a file: git -C <worktree> diff <merge-base> HEAD -M -- <path>

YOUR SHARD <id>  tier: <deep|standard|skim>  dimensions: <group>
  files:
    <path> (<status>, +a/-d, flags)
    ...
  related tests found by name or import: <paths>

GUIDANCE (from the base, not the head)
  <only the AGENTS.md / CLAUDE.md / REVIEW.md rules relevant to these files>

CLAIMS THAT TOUCH YOUR FILES
  <ids and text from the claims ledger>

HOW TO REVIEW
  Apply the severity scale, evidence grades and scope rules of
  `references/review-contract.md`.
  You may and should read outside your shard: callers, consumers, contracts, the
  baseline version of anything changed or deleted.
  For every deleted or weakened guard, validation, check, log or test in your
  files, state what it protected, whether something now does, and prove the answer
  with a grep or a test run.
  Check the baseline before calling something a regression.

RETURN candidates only, as JSON lines, no prose:
  {"id": "<shard>-<n>", "location": "path:line", "claim": "...",
   "evidence": "<quoted line, or the command and its result for an absence>",
   "failure_path": "<concrete trigger and consequence in the current code>",
   "scope": "current|pre-existing|latent", "dimension": "<which>"}
  Also return {"coverage": {"read": [...], "skimmed": [...], "not_read": [...]}}.
  If you found nothing in a dimension, say which checks you ran.
Do not assign severity. Do not pad: no failure path means no candidate.
```

Dimension groups for `deep` shards:

1. **correctness-reliability**: logic, state transitions, concurrency, atomicity,
   idempotency, retries, partial failure, resource cleanup, error propagation.
2. **security-removed-code**: authentication and authorization, trust boundaries,
   input validation, secrets, and every deletion of a protection (see above).
3. **coherence-contracts-tests**: agreement between components, wire and schema
   compatibility with consumers outside the diff, docs and ADR claims, tests that
   cover changed behaviour, tests deleted or weakened.
