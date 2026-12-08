# cc10x in Codex

This adapter supplies the host-specific meaning of the canonical cc10x skills and role prompts. Their intent routing, phase ordering, contracts, fresh review, test honesty and evidence requirements still apply. Use the user's existing authorization and project instructions. This port needs no personal bridge or separate agent installation.

## Source paths and invocation

The plugin root is the parent directory of this `codex` directory. Resolve it from this file's actual installed path. Source skills are `<plugin>/skills/<name>/SKILL.md`; roles are `<plugin>/agents/<role>.md`. Resolve relative references from those original directories. `${CLAUDE_PLUGIN_ROOT}` in source commands means this plugin root; build an actual absolute path before executing. Reading a file does not expand its environment placeholders.

Load only relevant source skills/references. Reading a skill applies its instructions when no native invocation tool exists. For setup or update, use the Codex commands in [README.md](README.md), overriding original Claude installation commands. Do not install Claude tools or configure Claude hooks to satisfy a Codex-only setup request.

## State and resume

Use the `state_root` from native SessionStart context. If it is absent, run:

```sh
python3 /absolute/plugin/scripts/cc10x_codex.py context --cwd /absolute/checkout
```

The command reads `CODEX_THREAD_ID` from the current shell when available. Otherwise supply the actual session ID with `--session-id`; never impersonate another session. A root calculation alone does not prove hooks ran: state whether enforcement is verified, disabled, or unknown. If neither hook context nor an actual ID is available, continue only through a labeled manual workflow/handoff artifact without claiming native hook enforcement.

Add `--init` when starting a cc10x workflow to create its own directory. No hook creates state in a project that has not opted in. Native state lives in `.cc10x/codex/<sha256(full session_id)>`. It stays stable on resume/compaction; new/forked sessions have separate roots. Native subagent hook events use the parent's ID, so their diagnostics belong to that workflow.

**Translate every source `.cc10x` state path to this native root**, including memory, workflows, event logs, snapshots, phase briefs, evidence, QA session artifacts and the artifact `state_root`. Preserve all other artifact fields and gates. Replace the source skeleton's Claude-default `.cc10x` value with this checkout-relative native root. Never use a global newest-artifact fallback. Unrelated external QA topology storage keeps its explicit home setting.

Every state-writing helper needs the same explicit root: hook process environment does not persist into agent tools. For shared helpers, set `CC10X_STATE_ROOT` on each invocation:

```sh
CC10X_STATE_ROOT=/absolute/checkout/.cc10x/codex/SESSION_HASH python3 /absolute/plugin/tools/phase_brief.py /absolute/plan.md 1
CC10X_STATE_ROOT=/absolute/checkout/.cc10x/codex/SESSION_HASH python3 /absolute/plugin/tools/review_package.py BASE HEAD
```

Use the actual returned root, not placeholders. Run from the target checkout and remove stale `CLAUDE_PROJECT_DIR` overrides from another host. An invalid native root is an error, never a fallback to Claude state.

For an explicit cross-host handoff, read the original artifact as evidence; record source host/session, checkout and revision; then create your own workflow and reconstruct phase obligations. Preserve open gates/proof gaps and spawn fresh agents with actual returned IDs. Never resume by mutating a foreign live artifact or reusing Claude task IDs. The parent router owns workflow/memory updates; children return contracts and write only assigned evidence paths.

## Actual native role dispatch

Heavy-check admission is shared with Claude: use the canonical `tools/heavy_check.py` command and stable per-user lock directory from agent-common. Do not translate that resource path into native workflow state or a plugin-version directory. Workflow receipts, review budgets and closure evidence remain session-scoped; an explicit cross-host handoff carries evidence/consumed allowance without mutating another live host's workflow. This helper is cooperative command admission, not automatic interception of shell tools.

This skill explicitly requests fresh subagents for the source role graph when delegation is available. It does not register fictional `cc10x:*` agent types. Use the actual native `spawn_agent`/collaboration equivalent and inspect its schema. Do not carry over Claude frontmatter model names, effort, tool allowlists or permissions; inherit parent settings unless the user chooses otherwise.

A plan phase's `### Build Tier` (`normalized_phases[].build_tier`) is advisory here: it never adds a model to a native spawn, Codex output keeps its current model handling, and the router writes no `build_tier_escalated` or `build_tier_degraded` entry.

Assemble canonical role instructions with:

```sh
python3 /absolute/plugin/scripts/cc10x_codex.py role code-reviewer --state-root /absolute/native/session/root
```

Include the returned original role body and declared preload paths in the subagent instructions, alongside the phase objective, acceptance criteria, worktree/BASE and evidence paths. The child reads the preload sources and this adapter. Independent reviewers get fresh context without the implementer's self-assessment. A read-only role instruction is not a separately enforced sandbox.

| Source primitive | Native behavior |
|---|---|
| `Agent(subagent_type="cc10x:ROLE", prompt=...)` | Spawn with assembled role instructions; record the real returned ID |
| `TaskCreate/List/Get/Update` | Artifact-only graph in `task_ids`, `phase_status`, `phase_cursor`, `results`; parent updates after validating each contract |
| `TaskOutput`, `SubagentHandback` | Native results/messages/wait; return the cc10x contract through the actual agent result |
| `Read`, `Glob`, `Grep`, `Bash`, `Edit/Write` | Available filesystem/search/shell/apply_patch tools in the assigned worktree |
| `Skill`, `WebFetch`, `AskUserQuestion`, `LSP` | Available skill/web/clarification/code-intelligence tool; otherwise canonical instructions, file search or conversation as appropriate |

`task_ids` are runtime references, not durable proof; phase state and evidence are authoritative. Respect native concurrency limits, wait for real dependencies, and never treat a spawn error as a completed role. If delegation is unavailable, preserve the original router's labeled inline/degraded behavior and report independent review as unverified. Never fabricate agent runs, approvals, tests or tool names.

## Hooks and capability boundaries

Trust is controlled by Codex. Use `/hooks` to review commands; never programmatically trust them or widen approval settings. Skills remain usable without trusted hooks, but hook enforcement/persistence is inactive.

- SessionStart performs Python preflight and scoped resume context sequentially in one command.
- Patch hooks enumerate Add/Update/Delete/Move targets and validate resulting workflow files only in this root. Feedback cannot undo writes. Workflow removal produces an explicit audit/feedback signal; unrelated and foreign files never select another session's state.
- Bash recognition remains heuristic and audit-only. Hook stdout can omit exit status: do not infer success or claim complete shell interception. Patch checks audit state without auto-claiming a mutation; the router still appends required workflow events.
- PreCompact, PostCompact and Stop preserve scoped snapshot/event behavior. Continuation Stop does not loop. Stop persistence does not independently prove all gates passed.
- SubagentStop records actual ID/type and an available contract marker. It never parses unstable transcripts or accepts a missing report as a valid contract. The parent validates actual returns.
- PostModelRequest records failed/cancelled requests diagnostically; it is not StopFailure. InstructionsLoaded has no equivalent; retain instruction provenance in dispatch evidence.
- Board/browser/MCP integrations require capabilities actually present in this host. Keep existing optional/failure behavior; never invent `ArtifactData`, authorization or external access. This port creates no scheduler or background work.
