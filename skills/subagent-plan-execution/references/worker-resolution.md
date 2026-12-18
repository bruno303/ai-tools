# Worker resolution

Before dispatching the first worker, resolve each kind:

1. If `.agents/plans/workers.md` exists, reuse the settings recorded there.
2. Otherwise, if the host runtime can resolve a profile named `executor` (or
   `reviewer`) through its native agent/profile selector, use that profile. Its
   model settings are the source of truth; do not override them and do not ask.
3. Otherwise, use a general-purpose subagent for that kind and ask the user for
   its model and effort (see below).

Ask only for the kinds that did not resolve to a profile. Use a single
question call covering all unresolved kinds. Discover model options through the
runtime's model lookup (chat models, the orchestrator's own provider first);
never guess model IDs. Offer "use the orchestrator's default" as an option. In
OpenCode, effort is the model variant, passed as `provider/model#variant` in the
dispatch `model` field.

Record the resolved settings in `.agents/plans/workers.md` (one line per kind:
profile name, or `general` plus model/variant) so a resumed run does not ask
again.

**Review mode**:

- Recommended setup: the reviewer is a stronger model than the executor.
- `review-mode: open | checklist` controls the task-level review. Default
  `open`. Use `checklist` when the user says the reviewer is a small/fast
  model, or when `plan.md` sets `review-mode: checklist`. Never infer it from
  a model name. Record it in `workers.md`.
- The final aggregate review always uses the full `code-review` skill.

| Workflow role | Kind |
|---|---|
| Task implementer | executor |
| Task-scoped fixer | executor |
| Lightweight task reviewer | reviewer |
| Final aggregate reviewer | reviewer |
| Final consolidated fixer | executor |
| Simplifier | executor |

Use the same resolved settings for every dispatch of a kind; the final reviewer
uses the same settings as the task reviewer. If the runtime exposes an `agent`
or `agent_type` field, set it to the profile name or the general-purpose agent.
If the runtime cannot set a model or effort on a dispatched worker, tell the
user and continue on the runtime default only after they confirm. The main agent
remains the orchestrator and does not switch to a worker profile.

## Model and reasoning settings

Never guess concrete model IDs. Use only a defined profile's settings or the
model and effort the user chose during worker resolution.
