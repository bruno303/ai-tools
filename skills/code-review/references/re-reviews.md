# Re-reviews

Apply this when reviewing a change that was already reviewed and then updated,
for example inside a review-fix loop. Skip it for a first review.

- **Review the new diff.** From the second round on, review only what changed
  since the last round, plus code that the new changes affect. Do not re-audit
  untouched code.
- **No repeats.** Do not report a finding that was already reported and is still
  open, or one the author resolved with a stated reason. Raise it again only with
  new evidence.
- **Flag the class.** When a finding is an instance of a repeatable mistake, name
  the pattern and list every occurrence in the change, so one fix covers all of
  them.
- **Step back after three rounds.** If a third round still finds Medium or higher
  issues, stop listing fixes. Tell the author to reconsider the approach and say
  which assumption keeps failing.
