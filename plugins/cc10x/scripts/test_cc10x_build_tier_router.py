"""Sonnet build tier S2 pins (12.12.0): builder dispatch model, escalation, artifact field, Codex advisory.

One file per build-tier slice, so parallel slices never write the same file; the release gate's
`pytest plugins/cc10x/scripts` step collects it.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.pop("CC10X_REPO_ROOT", None)  # the in-process import below must read this checkout
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from prompt_clause_assertions import PLUGIN, SKILLS, pinned_line, read  # noqa: E402

ROUTER = SKILLS / "cc10x-router"
REFS = ROUTER / "references"
MODEL_POLICY_LINE = "The Agent tool accepts a per-invocation `model` that outranks frontmatter. The router passes one only for a build-tier phase's `component-builder` (next paragraph); every other dispatch passes none: model selection stays in agent frontmatter. Two live rules: (1) never edit a gating agent's (`code-reviewer`, `integration-verifier`, `plan-gap-reviewer`) frontmatter below mid-tier — the cheapest tier rubber-stamps; (2) never downgrade a gating role to save tokens, including under `JUST_GO`."
DISPATCH_RULE = "**Build tier — the one per-dispatch `model`.** When the router dispatches `component-builder` for a planned phase (`build-implement`, or a BUILD `kind:remfix` it runs), it reads that phase's `normalized_phases[].build_tier`: `sonnet` passes `model: sonnet`; `inherit`, an absent field or any other value passes no `model`, exactly as before build tiers existed. A `phase:build-finish` REM-FIX counts toward no phase and passes no `model`. Escalation to `model: opus`, checkpoint continuations and the degrade path are in `references/remediation-and-research.md` `### Build tier escalation`. No other agent gets a per-dispatch `model`, and the Codex adapter ignores `build_tier`."


def test_router_build_tier_is_the_one_per_dispatch_model():
    text = read(ROUTER / "SKILL.md")
    assert pinned_line(text, MODEL_POLICY_LINE)
    assert pinned_line(text, DISPATCH_RULE)
    assert text.index(MODEL_POLICY_LINE) < text.index(DISPATCH_RULE) < text.index("ADVISORY — for humans tuning frontmatter")
    assert "but the router passes none" not in text
    assert "`model: sonnet` on `code-reviewer` and `failure-hunter` (the standard floor)" in text
    assert "(safely mechanical) and `model: inherit` everywhere else" not in text


def test_build_workflow_step_8_normalizes_build_tier():
    text = read(REFS / "build-workflow.md")
    for needle in (
        "   - `build_tier` — optional: `sonnet` or `inherit`, read from the phase's `### Build Tier` line",
        "any other value is stored as `inherit`",
        "never changes the task graph, the gates or another agent's model",
    ):
        assert needle in text, needle


def test_remediation_build_tier_escalation_section():
    text = read(REFS / "remediation-and-research.md")
    heading = "\n### Build tier escalation\n"  # whole-line count: item 2 also names the section inline
    assert text.count(heading) == 1
    assert text.index("### Change-something-before-re-dispatch") < text.index(heading) < text.index("### Rule matrix")
    for needle in (
        " For a phase whose `build_tier` is `sonnet`, this is `### Build tier escalation` below.",
        "Escalate to an explicit `model: opus`",
        "including the REM-FIX rule 1a creates for that return, even when it is the phase's first",
        "the breaker counted 1 or more REM-FIX rounds for this phase before creating this one",
        "without this REM-FIX's own `remediation_history` entry, which is appended when its task is created",
        "The first REM-FIX that follows a reviewer, hunter or verifier finding stays on Sonnet.",
        "or `PHASE_STATUS: partial` on any return but the dispute-only one",
        "is a PASS, not a non-PASS: it never escalates.",
        "A checkpoint continuation (`SKILL.md` \"A checkpoint return is not a failure\"",
        "keeps the phase's current model: `model: sonnet`, or `model: opus` once escalated.",
        "A `phase:build-finish` REM-FIX (the fix wave of `build-workflow.md` `### Final whole-branch review`) counts toward no phase",
        '`{event: "build_tier_escalated", phase_id, reason}`',
        "every later `component-builder` dispatch for it passes `model: opus`, including after resume",
        're-dispatch once with no `model` and append `{event: "build_tier_degraded", phase_id, reason}`',
        "Escalation changes the model of a cycle the breaker admitted, never the count.",
    ):
        assert needle in text, needle


def test_policy_optional_build_tier_and_status_history_entries():
    text = read(REFS / "workflow-artifact-and-hook-policy.md")
    phases = text.split("- `normalized_phases` stores", 1)[1].split("- Bright Data MCP", 1)[0]
    assert "  - `build_tier` — optional: `sonnet` or `inherit`; absent means `inherit`." in phases
    assert "- `build_tier_escalated`, `build_tier_degraded` and `build_tier_unknown` are `status_history` entries" in text


def test_codex_host_build_tier_is_advisory():
    text = read(PLUGIN / "codex" / "HOST.md")
    assert "A plan phase's `### Build Tier` (`normalized_phases[].build_tier`) is advisory here" in text
