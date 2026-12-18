# AI-Tools

Reusable agent and skill definitions for agentic software development workflows.

## Repository Overview

- `opencode/agents/`, `codex/agents/`, and `claude/agents/` contain the active `executor`, `reviewer`, and `codebase-reader` roles in each harness's native format.
- `archive/opencode/agents/` preserves the retired `architect`, `builder`, `reviewer`, and `spec-driver` definitions for reference; archived files are not installed.
- `skills/` contains reusable skills shared across agents.
- `benchmarks/` contains a harness-agnostic runner and repeatable scenarios for comparing models, skills, and workflows.

## Agents

Each harness ships three model-only profiles:

- **`executor`** selects the implementation model.
- **`reviewer`** selects the review model.
- **`codebase-reader`** selects the optional reconnaissance model used by
  `analyze-codebase` for unfamiliar or non-trivial repository reading.

The active agent files intentionally contain no behavioral prompt, handback schema, or workflow instructions. Skills provide those instructions and coordinate how the main agent uses each profile.

The former `architect`, `builder`, and `spec-driver` orchestration roles, along with the prior reviewer prompt, are archived under `archive/opencode/agents/`.

Model assignments are native to each harness: OpenCode uses
`openai/gpt-5.6-luna`, `openai/gpt-5.6-sol`, and
`openai/gpt-5.6-luna` for executor, reviewer, and codebase-reader;
Codex uses `gpt-5.6-luna`, `gpt-5.6-sol`, and `gpt-5.6-luna`; Claude uses
`haiku`, `sonnet`, and `haiku`. Customize model and, where supported,
reasoning-effort fields in the corresponding files under `opencode/agents/`,
`codex/agents/`, or `claude/agents/`.

## Skills

- **`skills/analyze-codebase/SKILL.md`** - map relevant files, call flow, boundaries, and patterns before edits.
- **`skills/write-rfc/SKILL.md`** - turn requirements and repository evidence into a proportional RFC, clarifying only material decisions before planning.
- **`skills/plan-implementation/SKILL.md`** - create a concrete implementation plan with a force-gated pattern decision, component/sequence diagrams, risks, and test strategy.
- **`skills/rfc-implementation-plan/SKILL.md`** - turn an approved or mostly-final RFC into an implementation-ready, repository-grounded plan compatible with normal harness implementation and, when explicitly invoked, `subagent-plan-execution`.
- **`skills/write-tests/SKILL.md`** - add or update behavior-focused tests at the right level.
- **`skills/run-verification/SKILL.md`** - run the smallest relevant checks first, then expand as needed.
- **`skills/open-pr/SKILL.md`** - turn a verified change into a PR whose body states intent, diagrams, blast radius, and the checks actually run instead of restating the diff.
- **`skills/code-review/SKILL.md`** - review code for correctness, regressions, architecture fit, and missing tests, using recorded plans and diagrams as evidence when present, and verify each finding with a concrete failure path before reporting it. Honors an optional root `REVIEW.md` for repo-specific review guidance and labels pre-existing issues separately. Supports `quick`, `standard`, and `deep` depth; deep runs parallel finders with a three-verifier vote. Re-reviews check only the new diff, skip repeats, and ask for a rethink after three rounds.
- **`skills/review-fix-loop/SKILL.md`** - explicitly run `/review-fix-loop [max-loops] [PR URL]` for read-only reviewer rounds and main-agent fixes with a reproduction and test gate on every fix, stopping when clean or at the cap without an extra final review.
- **`skills/prepare-pr-review/SKILL.md`** - turn a large PR into a focused human review guide with risk areas, color-coded Mermaid diagrams of the change, reading order, and reviewer questions without duplicating a full code review.
- **`skills/debug-failure/SKILL.md`** - isolate likely root cause for failing tests, builds, CI, or runtime behavior.
- **`skills/api-change-checklist/SKILL.md`** - checklist for API or contract changes.
- **`skills/db-change-checklist/SKILL.md`** - checklist for schema, query, migration, and rollout risk.
- **`skills/observability-instrumentation-check/SKILL.md`** - ensure logs/metrics/traces/alerts are actionable and low-noise.
- **`skills/project-coding-guidelines/SKILL.md`** - enforce repository-first architecture and placement conventions before implementation.
- **`skills/software-design/SKILL.md`** - choose SOLID-informed patterns only when a concrete design force justifies them, with a catalog, selection guide, and review checklist.
- **`skills/go-expert/SKILL.md`** - idiomatic, production-grade Go coding conventions.
- **`skills/nextjs-coding/SKILL.md`** - Next.js frontend conventions for readability, maintainability, and correctness.
- **`skills/simplify/SKILL.md`** - refine recently modified code for clarity and consistency without changing functionality.
- **`skills/subagent-plan-execution/SKILL.md`** - execute an existing implementation plan with lightweight task gates, one final aggregate code review, bounded fix passes, and non-looping quality gates.
- **`skills/grill-me/SKILL.md`** - identify only implementation-relevant ambiguities, infer safe defaults from the repository, and batch unresolved decisions instead of asking confirmation-only questions.
- **`skills/scaffold-clean-architecture/SKILL.md`** - scaffold a brand-new project with Clean Architecture layers, a working vertical slice, and an executable dependency check.
- **`skills/init-agents-md/SKILL.md`** - create or update the root `AGENTS.md` with workflows, commands, architecture, and agent working rules.

## Benchmarks

The benchmark runner compares coding-agent setups against the same isolated scenario and deterministic evaluators. A variant is just a command plus optional setup/environment, so OpenCode, Codex, Claude Code, custom orchestrators, different models, and different skill sets can all be compared without coupling the benchmark to a specific harness.

```bash
python3 benchmarks/benchmark.py run \
  benchmarks/scenarios/normalize-username/scenario.json \
  benchmarks/scenarios/deactivate-user \
  benchmarks/variants/opencode.example.json
```

Runs persist independent JSON results with success, verification output, and wall-clock time. Optional harness-exported token/call metrics are also preserved. Pass multiple scenario files or directories before the final variant path; use `--repeat 3` to `--repeat 5` for nondeterministic sampling, `--verbose` for live agent output, `--quiet` to suppress heartbeats and streaming, and `--results-dir DIR` to redirect result files. Use `benchmark.py compare` to aggregate each scenario/variant pair, with optional `--scenario NAME`, `--variant NAME`, and ISO-8601 `--since TIMESTAMP` filters. Invalid result JSONs are local, untracked artifacts; remove or quarantine them before comparison. The example OpenCode variants use `--auto`, so run them only in disposable workspaces without secrets.

See `benchmarks/README.md` for the detailed runner, scenario, and variant guide.

## Installation

Install all three active profiles for one harness into a target repository:

```bash
./install-agents.sh <opencode|codex|claude> <target-dir>
./install-agents.sh --clean <opencode|codex|claude> <target-dir>
```

Destinations are `<target>/agents` for OpenCode, `<target>/.codex/agents` for Codex, and `<target>/.claude/agents` for Claude. `--clean` removes only the selected harness's agent directory. The compatibility command `opencode/install.sh [--clean] [--remove-model] <target-dir>` remains available for OpenCode's existing workflow.

Install the skills from this repo globally (no clone required):

```bash
npx skills add https://github.com/bruno303/ai-tools --skill "*"
```

Or run `install-skils.sh`, which also installs external skills (`using-git-worktrees`, `skill-creator`, `caveman`):

```bash
./install-skils.sh
```

## Operating Model

- The main agent/orchestrator and skills own discovery, planning, approval, coordination, and final integration.
- `subagent-plan-execution` dispatches implementation and fix workers through the `executor` profile and review workers through the `reviewer` profile; those profiles own model selection while the skill owns behavior.
- `analyze-codebase` owns focused repository reconnaissance; it may use the `codebase-reader` profile for unfamiliar or non-trivial areas and falls back to the parent when unavailable. The reader reports evidence only; the parent remains responsible for interpretation and verification.
- Select the native model profile needed by the coordinating skill; the archived legacy definitions are not part of the active installation.
- Skills are loaded as needed based on task type (analysis, planning, API/DB changes, verification, review, debugging, language conventions).

## Running with open models

Keep the orchestrator and planner on a stronger model. Open "flash"-tier models (for example DeepSeek or Qwen flash variants) work best as the `executor`. Use one as the `reviewer` only with `review-mode: checklist`.

- **Never copy model IDs from this README.** Use the placeholders below and take real IDs from your provider's model list.
- **OpenCode:** set `model:` in `opencode/agents/executor.md` (and `reviewer.md`) to `<provider>/<model-id>`. Set `reasoningEffort` only if the provider supports it; otherwise remove it. A model variant can be selected as `<provider>/<model-id>#<variant>`.

  ```yaml
  ---
  mode: subagent
  model: <provider>/<model-id>
  ---
  ```

- **Claude Code:** subagent `model:` accepts the IDs your configured endpoint serves. To use an open model, run it behind an Anthropic-compatible gateway and set `model:` in `claude/agents/executor.md` to the ID the gateway exposes. Check the gateway's documentation for that ID.

  ```yaml
  ---
  name: executor
  description: Executor model profile.
  model: <gateway-model-id>
  ---
  ```

- Plan keys that help small models:
  - `review-mode: checklist` for the reviewer.
  - `verify-gate:` with the build and lint commands the orchestrator runs after each task.
  - `context-budget: 100000` for an open-model orchestrator.

  See the "Task fields" section of `skills/plan-implementation/SKILL.md` and `skills/subagent-plan-execution/references/brief_template.md`.

- Tool-calling caveats seen with flash models:
  - Prefer simple, single-purpose tools; disable MCP servers and tools the task does not need.
  - Keep tool argument schemas flat (no deeply nested objects).
  - Write files with the edit or write tool; do not ask the model to emit large diffs or whole files inline in its reply.
  - Keep handbacks short and in the prompt's fixed format. The orchestrator re-asks once on format errors.
