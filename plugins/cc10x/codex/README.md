# Native Codex support

This branded fork bundles 22 native skill entrypoints, the same 14 specialist role prompts used by Claude, and Codex lifecycle hooks. Python 3.9+ is required. Native discovery is verified with Codex CLI 0.174.0; older clients without plugin/hook support can read the skills manually but do not provide this port's native enforcement.

## Install and use

After this change is available on the branded branch:

```sh
codex plugin marketplace add yuvalraz/cc10x --ref branded-cc10x
codex plugin add cc10x@cc10x-branded
```

For a local checkout, replace the first command with `codex plugin marketplace add /absolute/path/to/cc10x`. Restart the Codex session, review the commands in `/hooks`, and invoke `cc10x-router` or ask Codex to use cc10x for the task. Hook trust is a separate user choice; installing the package does not trust hooks. Continuing without trust keeps skills available but skips native hooks.

Specialist roles use actual native subagents and the canonical role/preload instructions. They do not require a personal `agents/*.toml` installation. The [host adapter](HOST.md) supplies tool mappings and artifact-only task-graph rules. It also applies when a source skill mentions Claude-only tools, configuration or model names.

## State and handoff

Claude continues using `.cc10x/`. Codex writes to `.cc10x/codex/<sha256(session_id)>/`; each session has its own workflows, memory, snapshots and logs. A session resume keeps that root. A new session or fork starts a new root and imports an earlier handoff only deliberately. No cache/user configuration file is edited by the port.

The native SessionStart context supplies the exact root. Without hook context, `scripts/cc10x_codex.py context` can resolve it from the current shell's `CODEX_THREAD_ID`; `--session-id` is available when the actual ID is known. Add `--init` only when starting a cc10x workflow. The helper never substitutes a shared state root when identity is missing. Pass the root explicitly to shared state-writing helpers as documented in HOST.md; hook process environment does not persist into agent shell tools.

## Capability map

| Machinery | Native behavior |
|---|---|
| Skill/role guidance, router gates | Shared canonical sources through thin native adapters; actual fresh Codex subagents when available |
| SessionStart preflight/resume | One sequential wrapper, session-scoped state |
| Artifact integrity on patch edits | Enumerated Add/Update/Delete/Move targets in this session; bounded post-write checks, never rollback |
| Bash workflow writes | Heuristic audit only; raw hook stdout may omit exit status |
| PreCompact / PostCompact / Stop | Scoped snapshots/events; continuation Stop bounded |
| SubagentStop | Actual ID/type and available report marker; no transcript parsing or invented role completion |
| StopFailure | No exact equivalent; failed/cancelled PostModelRequest is diagnostic only |
| InstructionsLoaded | No equivalent; record provenance in the workflow/dispatch evidence |
| Board, browser and MCP tools | Optional; require real capabilities and existing authorization in the host |
| Background scheduling | No scheduler is added; hooks do not create future model turns |

Patch checks validate the resulting filesystem state, including corruption and stale plan-review closure, but do not infer successful mutation from unstructured tool output. The router remains responsible for event append and contract validation. Missing/disabled hooks or missing subagent tools must be reported honestly; readable instructions alone do not establish enforcement or independent review.

Patch validation shares a 10-second budget under the host's 15-second hook deadline. A timeout or invocation failure stops further checks, reports the unvalidated remainder and preserves any earlier blocking feedback. Execution failures return an error, while invalid or foreign hook inputs are skipped without selecting shared state. Native readers ignore non-regular workflow candidates and event logs; an explicitly checked non-regular artifact is reported as invalid.

## Update and remove

```sh
codex plugin marketplace upgrade cc10x-branded
codex plugin add cc10x@cc10x-branded
```

For a locally registered source, update that checkout first, then reinstall with `codex plugin add`. Review changed hooks on the next session. To remove only the Codex installation:

```sh
codex plugin remove cc10x@cc10x-branded
```

The host removes its plugin cache; project state is retained. Claude's installation, legacy workflow data and credentials are unaffected. Do not remove native state while a session is using it.

## Maintainer validation

```sh
python3 plugins/cc10x/tools/codex_generate.py --check
python3 plugins/cc10x/scripts/test_cc10x_codex.py
python3 plugins/cc10x/tools/release_gate.py
python3 plugins/cc10x/tools/codex_smoke.py
```

When a canonical skill changes, regenerate wrappers with `codex_generate.py`, then commit both together. The normal Python suite checks drift. The source prompts/references stay authoritative; generated wrappers contain discovery metadata, references and a source digest, not copied guidance.

The smoke test installs into disposable `CODEX_HOME`, queries the real `skills/list` and `hooks/list` APIs, and requires every hook to remain untrusted. It creates no model turn. Behavioral hook tests execute scripts with fixture payloads and isolated state. These checks prove packaging and the exercised event behavior; they do not claim a model-backed end-to-end workflow run. See current [hook contracts](https://learn.chatgpt.com/docs/hooks.md), [subagent configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents.md), and [plugin packaging](https://developers.openai.com/plugins/build/plugins) when updating the adapter.
