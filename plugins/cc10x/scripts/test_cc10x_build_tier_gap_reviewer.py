"""Sonnet build tier S3 pins (12.12.0): plan-gap-reviewer back on the capable tier and gating Sonnet-ready briefs.

One file per build-tier slice, so parallel slices never write the same file; the release gate's
`pytest plugins/cc10x/scripts` step collects it.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.pop("CC10X_REPO_ROOT", None)  # the in-process import below must read this checkout
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from prompt_clause_assertions import AGENTS, fm_scalar, parse_frontmatter, pinned_line, read  # noqa: E402

SONNET_READY_RULE = '   - On a PLAN-route plan, a phase where the first non-blank line after its `Build Tier` heading (any depth) starts with `` `sonnet` `` (lowercase only, as the router reads it) must pass every Sonnet-ready checklist item: (1) exact files, each with a line range or a named anchor; (2) the symbols to touch, by name; (3) contracts verbatim: signatures, schemas, response shapes, pinned lines; (4) concrete test cases, each input with its expected output; (5) exit criteria a command can check; (6) no open decisions and no "choose between" wording. A `sonnet` phase that fails one is a BLOCKING `hidden_assumptions` finding naming the phase and the failed item, because its builder would have to make the design call. A phase with `inherit`, any other value (it runs on inherit) or no `Build Tier` heading is never a finding for its tier. Exempt: a `direct`-mode plan and a QA-route plan (`qa-plan-review`, `qa-plan-review-2`).'
EXAMPLE = '- `hidden_assumptions`: Phase 2\'s `Build Tier` heading is followed by `` `sonnet` `` but its brief says "choose between a flag and a config key" (BLOCKING)'


def model_of(agent: str) -> str:
    return fm_scalar(parse_frontmatter(read(AGENTS / f"{agent}.md")), "model")


def test_gap_reviewer_blocks_a_sonnet_phase_failing_the_checklist():
    text = read(AGENTS / "plan-gap-reviewer.md")
    assert pinned_line(text, SONNET_READY_RULE)
    assert EXAMPLE in text


def test_gates_keep_the_capable_tier():
    assert model_of("plan-gap-reviewer") == "inherit"
    assert model_of("integration-verifier") == "inherit"
    assert model_of("code-reviewer") == "sonnet"
    assert model_of("failure-hunter") == "sonnet"
