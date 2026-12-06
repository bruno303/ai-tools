# Deep mode: parallel finders and verifier voting

Deep mode trades cost for precision. Use it only when requested, or when
`REVIEW.md` sets `Depth: deep`. It needs a harness that can dispatch subagents.
If it cannot, say so and run standard mode.

## 1. Find (parallel)

Dispatch one finder per dimension, in parallel:

- Correctness
- Reliability
- Feature coherence and project consistency
- Tests

Structural design is added when the change adds or alters a boundary,
abstraction, or dependency wiring.

Give each finder the diff, the change's purpose, the relevant project guidance,
and `REVIEW.md` if present. Each returns candidates only, in this shape:

```
id, location, claim, evidence (quoted), failure path, scope
```

Finders do not assign final severity or evidence grades. They do not see each
other's output.

## 2. Merge

Dedup candidates that point at the same location and the same root cause. Keep
the clearest wording. Candidates with no quoted evidence or no failure path are
dropped here.

## 3. Verify (vote)

For each merged candidate, dispatch **three** fresh verifiers. Each gets only the
diff and that one candidate's claim, location, and failure path. Do not pass the
finder's reasoning or the other verifiers' answers.

Each verifier independently tries to disprove the claim and returns:

```
verdict: CONFIRMED | REFUTED | UNSURE
evidence: quoted line or command output
check: what it ran or inspected, and the result
```

A verdict without a quoted line or a check result counts as `UNSURE`.

## 4. Decide

| Verdicts | Outcome |
|---|---|
| 2 or 3 `CONFIRMED` | Keep as a finding. Assign severity and evidence grade yourself from the verifiers' evidence. |
| Otherwise | Drop. If the claim names a real latent risk, move it to Observations. |

Record the split on each kept finding, for example `Votes: 2/3 confirmed`, so the
reader can see how contested it was.

Count verdicts, never scores. A `CONFIRMED` that cannot quote its evidence does
not count.

## Cost note

Deep mode runs roughly 4 finders plus 3 verifiers per candidate. Use it where a
missed bug costs more than the extra review time: authentication, authorization,
payments, persistence, wire compatibility.
