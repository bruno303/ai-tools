# Report template

Write the report in the language the user is using. Keep finding text short; the
coverage table is what makes the report trustworthy.

Use plain words and short sentences, as in the writing style of `review-contract.md`. Lead
with the point. Say what breaks and when, in one to three sentences per field. No
filler, no hedging; if you are unsure, put it in Observations. Table cells hold a
few words, not sentences.

```markdown
# Review of <title> (<PR or range>)

**Verdict:** <Approve | Approve with minor concerns | Changes requested | Major redesign required | Incomplete>
**Findings:** <N> (<x Critical, y High, ...>), <n> pre-existing. <k> decisions to confirm.
**Scale:** <files> files, +<a>/-<d>, <commits> commits. Depth: large mode, <D> deep / <S> standard / <K> skim shards.

## Coverage
| Tier | Files | Lines | How it was reviewed | Reviewed |
|---|---|---|---|---|
| deep | | | 3 finders per shard, verified | <n>/<n> shards |
| standard | | | 1 finder per shard | |
| skim | | | red-flag pass | |
| docs / seed | | | claims ledger | |
| skip | | | regeneration or `git diff -M` | |

Not reviewed: <paths and why, or "none">.
Tier adjustments I made: <promotions/demotions with reasons, or "none">.

## Findings
<each finding in the `review-contract.md` format, including Evidence grade, Check, Scope,
and `Votes: 2/3 confirmed`>

## Decisions to confirm
Deliberate choices that lower a protection, change a contract or ship before they
are accepted. They are not defects; a human should decide.
- <decision, where it lives, what it costs, who must confirm>

## Observations
<latent risks and speculative items; no severity>

## Claims ledger
| Id | Claim (source) | Result |
|---|---|---|
| C01 | | holds / contradicted at path:line / not checkable |

## Mechanical checks
| Check | Result | Notes |
|---|---|---|
| tests (head) | passed / failed / not run | |
| tests (base) | | |
| lint / types / build | | |
| API contract diff | | |
| migrations | | |
| image build | | |
| stale-reference grep | | |

## Not verified
<what the author listed as not run, what you could not run, and why it matters>
```

Rules:

- No `Approve` when a `deep` shard or a check guarding a `deep` area is missing;
  use `Incomplete` and name the gap.
- A clean result still carries the coverage table and the checks that were run.
- Group repeated mistakes as one class with every occurrence.
