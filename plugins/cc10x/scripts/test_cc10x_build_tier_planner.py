"""Sonnet build tier S1 pins (12.12.0): planner effort max, step 11a, the planning skill's Build Tier Assignment.

One file per build-tier slice, so parallel slices never write the same file; the release gate's
`pytest plugins/cc10x/scripts` step collects it.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.pop("CC10X_REPO_ROOT", None)  # the in-process import below must read this checkout
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from prompt_clause_assertions import AGENTS, SKILLS, fm_scalar, parse_frontmatter, pinned_line, read  # noqa: E402

STEP_11A = "11a. **Assign build tiers** — give every phase of a PLAN-route plan a `### Build Tier` line per the planning skill's `## Build Tier Assignment`: `sonnet` only when the phase brief passes all six Sonnet-ready checklist items, otherwise `inherit`, each with a one-line reason. To earn `sonnet`, sharpen the brief (exact anchors, verbatim contracts, concrete test cases); never relax the checklist. Exempt: a `direct`-mode plan and QA artifacts (`qa-plan`, `qa-re-plan`)."
CHECKLIST = (
    "1. exact files, each with a line range or a named anchor",
    "2. the symbols to touch, by name",
    "3. contracts verbatim: signatures, schemas, response shapes, pinned lines",
    "4. concrete test cases, each input with its expected output",
    "5. exit criteria a command can check",
    '6. no open decisions and no "choose between" wording',
)
PLACEMENT = "Put the heading directly under the phase heading, one heading level deeper than it (`#### Build Tier` under a `### Task N:` heading); readers accept any heading depth."


def test_planner_runs_at_max_effort():
    assert fm_scalar(parse_frontmatter(read(AGENTS / "planner.md")), "effort") == "max"


def test_planner_step_11a_sits_between_11_and_11b():
    text = read(AGENTS / "planner.md")
    assert pinned_line(text, STEP_11A)
    assert text.index("11. **Classify autonomy**") < text.index("11a. **Assign build tiers**") < text.index("11b. **Plan Self-Review")


def test_planning_build_tier_assignment_carries_the_d2_checklist():
    text = read(SKILLS / "planning" / "SKILL.md")
    assert pinned_line(text, "## Build Tier Assignment")
    assert all(pinned_line(text, line) for line in CHECKLIST)
    assert "A phase with no line is `inherit`, so a plan written before build tiers dispatches exactly as before." in text
    assert PLACEMENT in text
    assert text.index("## Test-Seam Selection Discipline") < text.index("## Build Tier Assignment") < text.index("## Wide-Refactor Phasing")
    template = text.split("## Task Structure", 1)[1].split("## Context References", 1)[0]
    assert "### Task N: [Component Name]\n#### Build Tier\n" in template


def test_planning_build_tier_format_contract():
    text = read(SKILLS / "planning" / "SKILL.md")
    for needle in (
        "`sonnet` or `inherit`, in backticks, then ` — ` and a one-line reason.",
        "Replace the whole bracketed placeholder: the value line begins with a backtick.",
        "The router passes `model: sonnet` for `sonnet` and no `model` for `inherit`.",
        "A `direct`-mode plan and QA artifacts carry none.",
        "Give `sonnet` only when the phase brief passes every item of the Sonnet-ready checklist",
        "otherwise give `inherit` and name the item it misses",
        "Earning `sonnet` means writing the brief until it passes, never lowering the bar. The gates do not follow the builder: reviewers and the verifier keep their own tiers.",
    ):
        assert needle in text, needle
    assert pinned_line(text, "`sonnet` — every edit is a quoted line at a named anchor, with its pin and test given")
    template = text.split("## Task Structure", 1)[1].split("## Context References", 1)[0]
    assert (
        "#### Build Tier\n[`sonnet` or `inherit`] — [one-line reason; `sonnet` only when the brief passes every Sonnet-ready checklist item]\n"
        in template
    )


def test_planning_linear_and_orca_hand_off():
    text = read(SKILLS / "planning" / "SKILL.md")
    for needle in (
        "### Linear and Orca hand-off",
        "`Agent notes`",
        "`build:sonnet` label",
        "orca orchestration worker-start` on the capable session model",
        "tools/phase_brief.py PLAN_FILE PHASE",
        "prints `wrote <path>: <n> lines`",
    ):
        assert needle in text, needle
