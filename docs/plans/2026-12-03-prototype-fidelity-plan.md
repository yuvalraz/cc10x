# Prototype Fidelity Plan

## Metadata
- Created: 2026-12-03
- Status: draft (revision 1, not yet fresh-reviewed)
- Verification Rigor: standard
- Plan Mode: execution_plan
- Workflow: wf-20261203T195150Z-d7b76ce2
- Worktree: /Users/yuvalraz/projects/oss/cc10x-wt-proto (branch yuvalraz/prototype-fidelity, base fork/branded-cc10x f659ad9)
- Change classification (checklist section 1): `wording_only_trust_sensitive` (a Tier 1 surface, `skills/verification/SKILL.md`, gains a pointer that decides PASS for UI work with a UI prototype in scope). Not `orchestration_sensitive`: no route, hook, contract field or task-graph change.

## Human Layer

**What.** One new reference file, `plugins/cc10x/skills/frontend/references/prototype-fidelity.md`, holds the prototype-to-build UI fidelity method (source: `.cc10x/methodology.md`) in cc10x voice. Six skills get a 1-2 line pointer to it, each conditional on a UI prototype being in scope. Three prompt-clause assertions pin the single source. Version 12.10.0 -> 12.11.0 with a CHANGELOG prompt change record.

**Why.** BN v2 passed tests and a visual skim, yet the user found a frame-level bug (page background vs the prototype's white rounded panel), an ad-hoc styling fix, and no comparison of hover, click, tooltip or focus states; a later read-only pass found 71 gaps. Plan, build, QA, review and verify each had a place to catch this and none had the method.

**Shape.** One slice, one PR, one builder. Everything is prose in one plugin plus three assertions and the version surfaces; the files are small and the CHANGELOG record describes the prose, so splitting buys nothing.

## Agreement Snapshot
- **Goal:** whenever a UI change has a UI prototype (HTML mock, Figma frame, screenshot spec), plan, build, QA, review and verify apply the fidelity method from one source of truth.
- **Constraints:** `docs/prompt-change-checklist.md` (classification, semantic drift review, release gate); do-no-harm additive only; no new agent, route or contract field; no prototype in scope => unchanged behavior; plain, active, short prose; one source of truth, no copied method text.
- **In Scope:** the SOT reference file; pointers in `frontend`, `planning`, `building`, `qa-strategy`, `verification`, `code-review` skills; 3 entries in `tools/prompt_clause_assertions.py`; version surfaces; CHANGELOG record.
- **Out of Scope:** agent `.md` files; router (`cc10x-router/**`) including its `prototype` exploration keyword; `plan-gap-reviewer` (loads no skills); `CONTEXT.md`; `harness_audit.py`; any hook or contract field.
- **Open Decisions:** none blocking. Eight recommended defaults below, unapproved until the user's plan-gate rule closes them.

## Differences from agreement
1. No agent file is edited. Each target agent preloads the skill that carries the pointer (planner: `planning`; component-builder: `building`; integration-verifier: `verification`; code-reviewer and failure-hunter: `code-review`; qa agents: `qa-strategy`). The brief allowed "and/or" and said not to add both when one suffices. Three of the four agents are Tier 1.
2. The method's term is "UI prototype", not bare "prototype". `cc10x:exploration` and the router already use "prototype" for a throwaway spike (`PROTOTYPE_QUESTION`, Hard Wall). The SOT defines the term once and says it is not a spike.
3. Three assertions are added to `plugins/cc10x/tools/prompt_clause_assertions.py` (code, not prose) so the single source and the six pointers cannot drift silently.
4. `CHANGELOG.md` `## [Unreleased]` is retitled `## [12.11.0] - 2026-12-03`, because that release ships the PR #1/#2 notes already under it; the new `### Prototype fidelity` subsection is added inside it.
5. Four docs status notes are bumped (the "registry status lines" surface); `harness_audit` fails `registry-banner-stale` without them.

## Recommended defaults (unapproved; each has a recommendation)
- **OD-1 Home per touch point.** Recommend: skills only (table below). Alternative: also add agent lines; rejected as duplication on Tier 1 surfaces.
- **OD-2 Path form.** Recommend: outside `frontend`, pointers name `${CLAUDE_PLUGIN_ROOT}/skills/frontend/references/prototype-fidelity.md` (the form `verification` already uses for `tools/live_harness_runner.py`); inside `frontend`, `references/prototype-fidelity.md`. The SOT states once that reading it is a plain Read, not activating `cc10x:frontend` (router: "Agents may not self-activate `frontend`").
- **OD-3 Design system cannot express a measured value (builder).** Recommend: no new checkpoint row. The SOT maps it to the existing Decision Checkpoint "Choosing between 2+ valid patterns" (hand-roll vs ticket the DS gap): FAIL with both options, unless the plan pre-decided. In a UI-prototype slice the Drift Classifier's "Missing token" row means ask before adding the token.
- **OD-4 Reviewer severity.** Recommend: ad-hoc styling that bypasses an existing DS prop or token is `MEDIUM` (the Drift Classifier's "One-off impl"). A state-matrix row the plan lists but the diff misses goes to `SPEC_COMPLIANCE` `MISSING`. No new blocking severity (ADR 0003).
- **OD-5 Verify gate mechanism.** Recommend: the planner writes the surfaces and state-matrix rows into the phase Exit Criteria; the verifier's existing Goal-Backward Lens and Evidence Array check them, one EVIDENCE scenario per row (computed values; hover, tooltip, focus screenshots). A row the environment cannot automate is labelled `Manual` with its checklist and reported, never assumed PASS. No new gate, no new field.
- **OD-6 Harness pins.** Recommend: 3 `prompt_clause_assertions` entries (P1 Produces); no `harness_audit.py` change.
- **OD-7 CHANGELOG layout.** Recommend: retitle `[Unreleased]` to `[12.11.0] - 2026-12-03` with no new empty `[Unreleased]` (the 12.10.0 bump had none); README row summarizes the whole release.
- **OD-8 Fan-out wording.** Recommend: advisory only ("a gap audit over many surfaces may be split by surface; cut fixes into plan phases by file area"). No router behavior implied.

## Durable Decisions
- SOT path: `plugins/cc10x/skills/frontend/references/prototype-fidelity.md` (stable).
- SOT headings, verbatim (pointers and assertions use them): `## When this applies`, `## 1. Fair comparison`, `## 2. Static style: measure outside in`, `## 3. Interaction-state matrix`, `## 4. Fixing: match, don't invent`, `## 5. Gap table`, `## Verify gate`, `## Per role`.
- Trigger phrase used by every pointer: "UI prototype".
- No agent file, router file, hook, contract field or route changes.

## Compatibility Contract (do no harm)
- **Additive only.** The six skill files gain lines and lose none: `git diff --numstat f659ad9 -- <six SKILL.md>` shows 0 deletions. No existing rule, required phrase, gate or contract field is removed or reworded.
- **No UI prototype in scope => unchanged behavior.** Every pointer starts its trigger with the UI-prototype condition, and the SOT's `## When this applies` says the file does not apply without one. Proof: assertion `prototype-fidelity: six pointers name the SOT under the UI-prototype trigger` (each pointer line contains both the SOT path and "UI prototype").
- **No new orchestration.** No route, agent, hook, contract field or blocking severity. Verify uses existing Exit Criteria + Evidence Array; build uses the existing Decision Checkpoint; review uses existing `MEDIUM` and `SPEC_COMPLIANCE`.
- **Version skew and rollback.** Prose and assertions only; an installed 12.10.0 keeps working; rollback is one revert of the merge commit.
- **No destructive paths.** Nothing deletes data or files.
- This contract is an exit criterion of P1.

## Plan-vs-Code Gaps

| Plan intent | Current code | Resolution |
| --- | --- | --- |
| Method says "prototype" | `skills/exploration/SKILL.md` and router line 442 use "prototype" for a throwaway spike | SOT term "UI prototype", defined once as not a spike (Difference 2) |
| Method: DS cannot express it -> stop and ask | `frontend/SKILL.md` Drift Classifier "Missing token -> Add the token to the system" | SOT: in a UI-prototype slice, ask before adding the token; classifier text unchanged (OD-3) |
| Method section 3.7 inventory | `frontend/SKILL.md` `### Mock-Fidelity Inventory` already covers ingredients | SOT inventory row points to it; no restatement |
| Every agent should know the method | `cc10x:frontend` reaches agents only through SKILL_HINTS; `code-reviewer.md` line 42 forbids self-activating it | Full-path pointers in preloaded skills; SOT says reading it is a plain Read (OD-2) |
| Builder "stop and ask" | Builders cannot ask; they return FAIL at Decision Checkpoints | Map to existing "Choosing between 2+ valid patterns" row (OD-3) |
| Verify gate blocks | ADR 0003: only CRITICAL/HIGH and existing gates block | Gate rides on plan Exit Criteria + Evidence Array, not a new severity (OD-4, OD-5) |

## Codebase Reality Check: harness pins found and how the plan meets them

| Pin | Where | Effect on this plan |
| --- | --- | --- |
| frontend reference existence + required phrases | `tools/harness_audit.py` ~704-712, 1099-1135 | Existing frontend phrases (`references/design-md-authoring.md` etc.) stay; new file is additive. No harness_audit change (OD-6). |
| `description_hygiene` (frontend, verification) | `harness_audit.py` ~1138-1165 | Frontmatter `description:` untouched in every file. |
| `building: reference list has load triggers` (`count("load when") >= 3`) | `prompt_clause_assertions.py` ~1834 | New entry adds a "load when"; count only grows. |
| `code-review: reference list has load triggers` (`load when` >= 2 and `load whenever`) | ~1840 | Same; existing lines untouched. |
| qa-strategy: no `## Reference files` heading; every backticked `references/*.md` must exist under `qa-strategy/` | ~5745 | Pointer goes inline under `## The scenario matrix`, no heading; path written as `${CLAUDE_PLUGIN_ROOT}/skills/frontend/references/prototype-fidelity.md` so the regex `` `(references/...)` `` does not match it. |
| qa-strategy artifact template table byte-stable (PP-43) | qa-strategy assertions | Not touched. |
| building reference must not send BUILD agents to `qa-strategy` (E3) | ~5736 | SOT never points at `qa-strategy`. |
| planning `## Task Structure` block pinned; plan-gap-reviewer reads only that block | `PLAN_TEMPLATE_READ`, planning assertions | Pointer goes in `## Reference Files`, not in Task Structure. |
| frontend motion rules, anti-grade-inflation line | ~2299-2331 | Not touched; SOT does not restate motion rules. |
| `pinned_line` = exactly once | many | SOT and pointers copy no pinned line. |
| CHANGELOG `## [{version}]` must exist; Savings heading before `\n## [12.10.0]` | `harness_audit.py` ~630; assertion ~5984 | `## [12.11.0]` added by retitle; Savings heading stays above `## [12.10.0]`. |
| README `**Current version:**`, every `cc10x vX.Y.Z` = plugin.json | `doc_consistency_check.py` ~172-180; `harness_audit.py` ~626 | Bump all README sites (line 24, 872, new row before 876, 990). |
| marketplace `metadata.version` = plugin.json; descriptions equal | `harness_audit.py`, `doc_consistency_check.py` ~85 | Bump `metadata.version` and `metadata.description` prefix; plugin description has no version. |
| Status note product line >= current minor (4 docs) | `check_living_docs`, `PRODUCT_LINE_DOCS` | Bump notes in `docs/router-invariants.md`, `docs/prompt-invariants.md`, `docs/agent-contract-registry.md`, `docs/prompt-surface-inventory.md`. |
| prompt-surface-inventory: one entry per skill/agent; backticked paths must exist | `_INVENTORY_PATH` | No new skill; inventory entry unchanged apart from status note. |
| agent-contract-registry: one row per agent | `_REGISTRY_ROW` | No agent added. |
| Line or word budgets | none found in tools | n/a |
| Tier review | `docs/prompt-surface-inventory.md` | verification Tier 1 -> harness_audit + workflow_replay_check + manual semantic review + diff review + change record. planning, building, code-review, qa-strategy Tier 2; frontend Tier 3. |
| ADRs | `docs/adr/0001..0003` | 0003 (blocking severity) honored by OD-4; 0001 seam gate untouched; 0002 n/a. |
| PINV-006 / INV-017 skills advisory | `docs/prompt-invariants.md`, `docs/router-invariants.md` | SOT says user, `CLAUDE.md`, repo standards and the approved plan outrank it. |

## SOT outline: `plugins/cc10x/skills/frontend/references/prototype-fidelity.md`
Adapted from `.cc10x/methodology.md`; principle and structure copied, wording rewritten in cc10x voice. Target about 70-90 lines.
1. Title + one line: compare a UI build to its UI prototype by measurement and state, not by eye.
2. `## When this applies` — a UI prototype is a design reference the change must match: HTML mock, Figma frame or screenshot spec named in the request, plan or design file. It is not an exploration spike. No UI prototype: this file does not apply. User, `CLAUDE.md`, repo standards and the approved plan outrank it. Reading this file is a plain Read, not activating `cc10x:frontend`.
3. Why (3 bullets from BN v2: frame bug, invented fix, untested states).
4. `## 1. Fair comparison` — serve over http (`python3 -m http.server`); same window width; compare behavior and style, not mock numbers; list every surface on both sides.
5. `## 2. Static style: measure outside in` — `getComputedStyle` property list; frame -> sections -> components; overflow (`scrollWidth` vs `clientWidth`).
6. `## 3. Interaction-state matrix` — 7 rows (hover, click, tooltips, keyboard, linked controls, state lifecycle, inventory). Inventory row points to `SKILL.md` `### Mock-Fidelity Inventory`; keyboard row points to `references/accessibility-and-forms.md`.
7. `## 4. Fixing: match, don't invent` — measured value -> DS component/prop; grep the DS catalog first; no ad-hoc CSS; classify drift with `SKILL.md` `### Design-System Drift Classifier`; DS cannot express it -> builder FAIL per OD-3.
8. `## 5. Gap table` — table header `| id | surface | element | state | prototype | build | evidence | H/M/L |` plus a "matches" list; OD-8 advisory split.
9. `## Verify gate` — a UI change with a UI prototype is not PASS until its listed state-matrix rows pass with evidence (computed values; before/after hover, tooltip, focus screenshots, not only the resting view); per OD-5.
10. `## Per role` — one line each: plan (Exit Criteria list surfaces + rows), build (sections 2 and 4), QA (rows as scenarios), review (OD-4), verify (`## Verify gate`).

## Pointer table (exact location, gist)

| # | File | Location | Gist (1-2 lines) |
| --- | --- | --- | --- |
| 1a | `plugins/cc10x/skills/frontend/SKILL.md` | `## Reference Files`, new bullet after line 24 (`design-md-inspiration-index.md`) | `references/prototype-fidelity.md` — load when a UI change has a UI prototype: measure, state matrix, gap table, verify gate. |
| 1b | same | `### Mock-Fidelity Inventory`, new line after line 85 | With a UI prototype, this inventory is one row of the state matrix in `references/prototype-fidelity.md`; run the whole method. |
| 1c | same | `## Mode: CRITIQUE`, new line after line 103 | With a UI prototype, critique also outputs the gap table in `references/prototype-fidelity.md`. |
| 2 | `plugins/cc10x/skills/planning/SKILL.md` | `## Reference Files`, new bullet after line 17 | `${CLAUDE_PLUGIN_ROOT}/skills/frontend/references/prototype-fidelity.md` — load when a UI task has a UI prototype; its Exit Criteria list the surfaces and state-matrix rows (`## Per role`). |
| 3 | `plugins/cc10x/skills/building/SKILL.md` | `## Reference Files`, new bullet after line 21 | same path — load when the phase builds UI against a UI prototype: measure outside in, map values to DS props, no ad-hoc CSS, FAIL when the DS cannot express it. |
| 4 | `plugins/cc10x/skills/qa-strategy/SKILL.md` | `## The scenario matrix`, new paragraph after table line 41 (before `### Error-handling scenarios`) | With a UI prototype, each interaction-state matrix row in (same path) is a scenario source, observed at the UI point. |
| 5 | `plugins/cc10x/skills/verification/SKILL.md` | `## Reference Files`, new bullet after line 17 | same path — load when the change is UI with a UI prototype; its `## Verify gate` decides PASS for that change. |
| 6 | `plugins/cc10x/skills/code-review/SKILL.md` | `## Reference Files`, new bullet after line 19 | same path — load when the diff builds UI against a UI prototype; flag ad-hoc styling that bypasses DS props (`## Per role`). |

Line numbers are at base f659ad9; the builder anchors on the quoted neighbor text, not the number.

## Version-bump surfaces (12.10.0 -> 12.11.0)
- `plugins/cc10x/.claude-plugin/plugin.json` `version`.
- `.claude-plugin/marketplace.json` `metadata.version` and the `cc10x v12.10.0 -` prefix of `metadata.description`.
- `README.md`: line 24 `**Current version:**`; line 872 summary `(v5.3 → v12.11.0)`; new top row `| **v12.11.0** | ... |` above line 876; footer line 990 `cc10x v12.11.0`.
- Status notes (line 3) in the four `PRODUCT_LINE_DOCS`, same wording pattern as 5430eb8: "Aligned to the `v12.11.0` product line as released on 2026-12-03 (v12.11.0; the release before it was v12.10.0)".
- `CHANGELOG.md` per OD-7, with `### Prototype fidelity` holding the section 5 record: what changed; why safe (Compatibility Contract); source (BN v2 method, `.cc10x/methodology.md`); surfaces changed; copied principle and structure, not wording; invariants untouched (PINV-006, INV-017, ADR 0003, all pinned lines); claim boundary (pointers guide agents that read them; nothing enforces that a UI prototype was detected).
- Checked, unchanged: `plugins/cc10x/evals/BASELINE.md` (per-release eval tree, not a bump surface; 5430eb8 did not touch it), `docs/adr/0002` amendment heading, `scripts/test_cc10x_validators.py` (fixture version, version-agnostic).

## Phase P1: Prototype fidelity method, pointers, pins and release (single slice)
- **phase id:** P1
- **Objective:** ship the SOT, the six pointers, the three assertions and the 12.11.0 surfaces in one PR.
- **Inputs:** `.cc10x/methodology.md`, `.cc10x/brief-plan.md`, this plan.
- **Files/Surfaces:** `plugins/cc10x/skills/frontend/references/prototype-fidelity.md` (new); `plugins/cc10x/skills/{frontend,planning,building,qa-strategy,verification,code-review}/SKILL.md`; `plugins/cc10x/tools/prompt_clause_assertions.py`; `plugins/cc10x/.claude-plugin/plugin.json`; `.claude-plugin/marketplace.json`; `README.md`; `CHANGELOG.md`; `docs/router-invariants.md`; `docs/prompt-invariants.md`; `docs/agent-contract-registry.md`; `docs/prompt-surface-inventory.md`.
- **Depends on:** none.
- **Enables:** none (last slice).
- **Allowed scope:** the files above, additive edits only (version strings and the `[Unreleased]` heading are the only replaced text).
- **Out-of-scope drift:** any agent `.md`; router files; rewording an existing rule; a new Decision Checkpoint row; a new severity; `harness_audit.py`; `CONTEXT.md`; restating motion, accessibility or Drift Classifier text inside the SOT.
- **Expected artifacts:** the files above; release gate output in `.cc10x/` (summary only when passing).
- **Required checks:** see Checks to run.
- **Checkpoint type:** none (AFK).
- **Validation level:** Deterministic (`prompt_clause_assertions`, release gate exit 0).
- **Durability:** stable.
- **Exit criteria:** RED observed for the three new assertions before the SOT exists; all three pass after; `python3 plugins/cc10x/tools/release_gate.py` ends `RELEASE GATE: OK`; `git diff --check` clean; Compatibility Contract holds (0 deletions in the six SKILL.md files; every pointer carries the UI-prototype trigger); CHANGELOG record present.
- **test_seams:** `plugins/cc10x/tools/prompt_clause_assertions.py` (existing prompt-text seam); `plugins/cc10x/tools/release_gate.py` (existing whole-tree seam). No new seam.

**Order inside P1 (test first):** (1) add the three assertions, run `--only prompt_clause_assertions`, record RED (missing SOT / pointers); (2) write the SOT; (3) add the six pointers; GREEN; (4) bump `plugin.json`, run `--only harness_audit`, record RED (README/CHANGELOG/status mismatch); (5) bump the remaining surfaces and write the CHANGELOG record; GREEN; (6) full gate + `git diff --check` + numstat check; (7) manual semantic drift review (checklist section 2) of the verification pointer and the SOT, recorded in the CHANGELOG record.

**Consumes:** none.

**Produces:** (verbatim)
- File `plugins/cc10x/skills/frontend/references/prototype-fidelity.md` with headings `## When this applies`, `## 3. Interaction-state matrix`, `## Verify gate`, `## Per role`.
- Assertion `prototype-fidelity: SOT reference holds the method` — file exists; has those four headings; contains `getComputedStyle` and `UI prototype`.
- Assertion `prototype-fidelity: six pointers name the SOT under the UI-prototype trigger` — `frontend/SKILL.md` contains `references/prototype-fidelity.md`; the other five SKILL.md files each have a line containing both `skills/frontend/references/prototype-fidelity.md` and `UI prototype`.
- Assertion `prototype-fidelity: method text single-sourced` — `getComputedStyle` and `Interaction-state matrix` appear in no other `plugins/cc10x/skills/**/*.md` or `plugins/cc10x/agents/*.md`.
- CHANGELOG heading `## [12.11.0] - 2026-12-03` and subsection `### Prototype fidelity`.

#### Input space

| Input | Expected outcome | Test |
| --- | --- | --- |
| UI change with a UI prototype (HTML mock, Figma frame, screenshot spec) | Agents follow the pointer and apply the method | `prototype-fidelity: six pointers name the SOT under the UI-prototype trigger` |
| UI change with no UI prototype | Pointer trigger does not fire; behavior unchanged | same assertion (trigger present) + numstat 0 deletions |
| Non-UI change | Unchanged | numstat 0 deletions in the six SKILL.md files |
| Exploration spike called "prototype" | Not a UI prototype; SOT `## When this applies` says so | `prototype-fidelity: SOT reference holds the method` (contains `UI prototype`); manual review of the definition line |
| Plan pre-decided a DS gap | Builder follows the plan; no FAIL | manual semantic review of SOT section 4 against `building` Decision Checkpoints ("plan didn't pre-decide") |

#### Failure modes

| Failure | Outcome (loud or closed) | Test |
| --- | --- | --- |
| A pointer omitted or the SOT path misspelled | Loud: assertion fails | `prototype-fidelity: six pointers name the SOT under the UI-prototype trigger` |
| Method text copied into a skill or agent | Loud: assertion fails | `prototype-fidelity: method text single-sourced` |
| qa-strategy pointer written as bare `references/...` | Loud: existing qa-strategy pointer-exists assertion fails | existing `qa-strategy: no DRAFT or PLACEHOLDER marker ...` |
| A version surface missed | Loud: harness_audit / doc_consistency_check fail | `release_gate.py` |
| An existing line reworded or deleted | Loud | `git diff --numstat f659ad9 -- <six SKILL.md>` deletions = 0; existing pinned-line assertions |
| Verify gate read as a new blocking rule for non-prototype UI | Closed by wording: gate text is conditional | manual semantic drift review (checklist section 2), recorded in CHANGELOG |
| No browser automation where verifier runs | Closed: row labelled `Manual` and reported, never PASS | manual review of SOT `## Verify gate` against verification `## Validation Levels` |

#### Touched surfaces

Sweep: `command grep -rnIiE "prototype|mock-fidelity|design.system|12\.10\.0" plugins/cc10x/skills plugins/cc10x/agents plugins/cc10x/.claude-plugin .claude-plugin README.md docs/*.md plugins/cc10x/evals plugins/cc10x/scripts`

| Surface | Kind | Action |
| --- | --- | --- |
| `plugins/cc10x/skills/frontend/references/prototype-fidelity.md` | doc (producer) | create: SOT |
| `plugins/cc10x/skills/frontend/SKILL.md` (Reference Files, Mock-Fidelity Inventory, CRITIQUE) | doc (consumer) | update: pointers 1a-1c |
| `plugins/cc10x/skills/planning/SKILL.md` | doc | update: pointer 2 |
| `plugins/cc10x/skills/building/SKILL.md` | doc | update: pointer 3 |
| `plugins/cc10x/skills/qa-strategy/SKILL.md` | doc | update: pointer 4 |
| `plugins/cc10x/skills/verification/SKILL.md` | doc (Tier 1) | update: pointer 5 |
| `plugins/cc10x/skills/code-review/SKILL.md` | doc | update: pointer 6 |
| `plugins/cc10x/tools/prompt_clause_assertions.py` | checker | update: 3 assertions appended to `ASSERTIONS` |
| `plugins/cc10x/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | producer | update: version |
| `README.md` lines 24, 872, 876, 990 | doc | update: version + release row |
| `CHANGELOG.md` | doc | update: OD-7 + record |
| `docs/{router-invariants,prompt-invariants,agent-contract-registry,prompt-surface-inventory}.md` line 3 | doc | update: status note |
| `plugins/cc10x/skills/frontend/references/design-md-authoring.md` (design-system, screenshot hits) | doc | checked, unchanged: DESIGN.md authoring, not prototype comparison |
| `plugins/cc10x/skills/exploration/SKILL.md` (prototype = spike) | doc | checked, unchanged: SOT disambiguates instead |
| `plugins/cc10x/skills/cc10x-router/SKILL.md:442` (`prototype` exploration keyword) | orchestration | checked, unchanged: out of scope (no router change); see risk R4 |
| `plugins/cc10x/skills/debugging/SKILL.md:133` (throwaway prototypes) | doc | checked, unchanged: unrelated |
| `plugins/cc10x/skills/architecture/SKILL.md:13` ("Design systems") | doc | checked, unchanged: unrelated meaning |
| `plugins/cc10x/evals/BASELINE.md:147` | doc | checked, unchanged: eval tree history |
| `plugins/cc10x/scripts/test_cc10x_validators.py:835` | checker | checked, unchanged: fixture version |
| `docs/adr/0002-advisory-onramp-workflows.md:54` | doc | checked, unchanged: historical amendment |
| `plugins/cc10x/agents/*.md` | prompt | checked, unchanged: OD-1 |

## Dependency graph
Single slice: P1 alone, no parallel lanes, no stacked PRs. The surfaces are all prose in one plugin and the CHANGELOG record describes the prose; a second slice would share `CHANGELOG.md` and the assertions file with the first.

## Functionality Flow Mapping
```
Flow: UI change with a UI prototype through BUILD
1. Planner writes surfaces + state rows into Exit Criteria → test: pointer assertion (planning)
2. Builder measures outside in, maps to DS props → test: pointer assertion (building)
3. Reviewer flags ad-hoc styling as MEDIUM → test: pointer assertion (code-review)
4. Verifier requires row evidence before PASS → test: pointer assertion (verification) + SOT assertion (`## Verify gate`)
Error paths:
- DS cannot express a value → builder FAIL via existing checkpoint → manual semantic review
- No UI prototype → nothing fires → numstat 0 deletions + trigger in every pointer
```

## Risk-Based Testing Matrix

| Risk | Probability | Impact | Test Required |
| --- | --- | --- | --- |
| R1 Pointer or SOT path drift later | med | med | deterministic: `prototype-fidelity: six pointers ...` |
| R2 Duplicated method text | med | med | deterministic: `prototype-fidelity: method text single-sourced` |
| R3 Version surface missed | med | high | deterministic: release gate |
| R4 "prototype" request routed to exploration spike by the router keyword | low | med | manual: note in CHANGELOG claim boundary; router keyword change is out of scope for this plan and goes to the BUILD-DONE leftovers ticket |
| R5 Verifier reads gate as blocking non-prototype UI | low | high | manual: semantic drift review (Tier 1) |
| R6 Agents skip a "load when" reference | med | med | manual: claim boundary states pointers guide, nothing enforces detection |

## Assumptions
- `${CLAUDE_PLUGIN_ROOT}` resolves inside skill text — proven_by_code (`skills/verification/SKILL.md` runs `python3 "${CLAUDE_PLUGIN_ROOT}/tools/live_harness_runner.py"`).
- Target agents preload the edited skills — proven_by_code (agent frontmatter `skills:`).
- `frontend` arrives only through SKILL_HINTS — proven_by_code (router `### Deterministic skill hints`), hence full-path pointers in the other skills.
- No line or word budgets pin these files — proven_by_code (grep of `plugins/cc10x/tools/*.py`).
- MEDIUM does not block BUILD — proven_by_code (ADR 0003).

## Checks to run
1. `python3 plugins/cc10x/tools/release_gate.py --only prompt_clause_assertions` — RED before SOT, GREEN after.
2. `python3 plugins/cc10x/tools/release_gate.py --only harness_audit` — RED after plugin.json bump, GREEN after all surfaces.
3. `python3 plugins/cc10x/tools/release_gate.py` — ends `RELEASE GATE: OK` (Tier 1 also needs `workflow_replay_check`, included).
4. `git diff --check`.
5. `git diff --numstat f659ad9 -- plugins/cc10x/skills/{frontend,planning,building,qa-strategy,verification,code-review}/SKILL.md` — deletions column 0.
6. Manual: checklist section 2 drift questions and section 4 Tier 1 outcomes for `verification/SKILL.md`, answers in the CHANGELOG record.

Plan-review-gate: SPEC_GATE_PASS at iteration 2 of 3 (iteration 1 failed on a missing Plan-vs-Code Gaps table and Codebase Reality Check heading; both added).

Self-review: no cross-phase reference drift (single phase; every Produces name is used verbatim in Failure modes, Input space and Flow Mapping).
