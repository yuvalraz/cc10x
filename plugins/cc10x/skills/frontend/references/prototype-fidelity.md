# Prototype Fidelity

Compare a UI build to its UI prototype by measurement and by state, not by eye. This file is the one source of truth for the method; other skills point here and do not restate it.

## When this applies

- A **UI prototype** is a design reference the change must match: an HTML mock, a Figma frame or a screenshot spec named in the request, the plan or a design file.
- It is not an exploration spike. `cc10x:exploration` and the router use "prototype" for throwaway code that answers one design question; that is not a UI prototype.
- No UI prototype in scope: this file does not apply, and nothing below changes behavior.
- The user, `CLAUDE.md`, repo standards and the approved plan outrank this file.
- Reading this file is a plain Read of `skills/frontend/references/prototype-fidelity.md` under the cc10x plugin root. It does not activate `cc10x:frontend`.

Why it exists. A build passed its tests and a visual skim, and the user still found:

- a card that "looked broken" because the page frame was wrong (gray body background where the UI prototype had a white rounded panel), while the card itself matched;
- a first fix that invented ad-hoc styling instead of matching the UI prototype;
- no comparison of hover, click, tooltip or focus states at all. A later read-only pass found 71 gaps, 6 high, including drill-down views that did not exist.

## 1. Fair comparison

- Serve the UI prototype over http (`python3 -m http.server`). Browsers block `file://` pages for automation.
- Use the same window width for the UI prototype and the build.
- Compare behavior and style, not numbers: UI prototype data is mock data.
- Navigate the UI prototype with its own navigation. List every surface (page, drawer, tab, modal) on both sides before comparing any of them.

## 2. Static style: measure outside in

- On each surface, read `getComputedStyle` on the UI prototype and on the build: background, border, radius, padding, margin, gap, font size and weight, color, width and overflow.
- Measure from the outside in: page frame first (body, main and shell background, panel radius, page margins), then section containers, then components. A component can match exactly while the frame around it is wrong, and the frame is where "it looks broken" usually comes from.
- Check horizontal overflow per page and per card: `scrollWidth` greater than `clientWidth` is a gap.

## 3. Interaction-state matrix

For each interactive element on each surface, record the UI prototype and the build side by side:

| Row | What to compare |
| --- | --- |
| Hover | background or color change, cursor, underline, row highlight; chart hover (crosshair, point highlight); map hover |
| Click | what it does (sort, expand, open drawer or detail, switch tab, open menu, navigate), the active or selected look, whether a second click toggles back; for a drill-down, which view opens and what it holds |
| Tooltips | every (?) icon, truncated-text tooltip and chart tooltip: exact text, placement, trigger (hover, focus or click), content order, number format (decimals, units, sign), rows included |
| Keyboard | Tab reaches it, focus ring is visible, Enter or Space activates it; the rules are in `accessibility-and-forms.md` in this folder |
| Linked controls | controls that must agree: header sort and a Sort dropdown, chart toggle and ranking toggle, legend click hides a series, "Group by: None" gives a flat list |
| State lifecycle | what reopening a drawer or item shows (reset to the first tab?), empty, loading, pagination style ("Load more" or pages) |
| Inventory | elements present on one side only (columns, buttons, icons, export actions, column-manager entries); use the frontend skill's `### Mock-Fidelity Inventory` for the ingredient list |

## 4. Fixing: match, don't invent

- Every fix maps a measured UI prototype value onto a design-system component, prop or token. No ad-hoc CSS.
- Grep the design-system catalog before building any UI piece; an existing component beats a look-alike.
- Classify each deviation with the frontend skill's `### Design-System Drift Classifier`. In a UI-prototype slice, a "Missing token" is a question, not a license: do not add the token on your own.
- When the design system cannot express a measured value, a builder does not hand-roll a look-alike. Treat it as the Decision Checkpoint "Choosing between 2+ valid patterns" (hand-roll it, or ticket the design-system gap) and return FAIL with both options. New rule, stated here: when the approved plan already decided that gap, follow the plan and do not FAIL.

## 5. Gap table

Write one gap table per surface, plus a list of what matches so coverage is visible:

| id | surface | element | state | prototype | build | evidence | H/M/L |
| --- | --- | --- | --- | --- | --- | --- | --- |

- Evidence is computed values or a screenshot, never "looks the same".
- A gap audit over many surfaces may be split by surface across read-only checkers. Cut the fixes into plan phases by file area. This is advice, not a router behavior.

## Verify gate

- A UI change with a UI prototype is not PASS for "matches the prototype" until the state-matrix rows for its surfaces pass with evidence: computed values, and before/after screenshots of hover, tooltip and focus states, not only the resting view.
- The rows come from the phase Exit Criteria. When no plan lists them (no plan, trivial scope, an older plan), the verifier derives the rows from the UI prototype's surfaces itself, using section 3.
- Each row is one EVIDENCE scenario in the existing Evidence Array. A row the environment cannot automate is labelled `Manual` with its checklist and reported as such, never assumed PASS. A `Manual` row is reported with Result `BLOCKED`, counted in `SCENARIOS_BLOCKED`, until a human confirms it, so the phase cannot read as a full PASS.
- This gate adds no new blocking severity, contract field or route; it rides on the existing Exit Criteria and Evidence Array.

## Per role

- **Plan:** the phase Exit Criteria list the surfaces and their state-matrix rows.
- **Build:** measure outside in (section 2) and fix by matching (section 4).
- **QA:** each state-matrix row is a scenario, observed at the UI.
- **Review:** ad-hoc styling that bypasses an existing design-system prop or token is `MEDIUM` (a "One-off impl"). A state-matrix row the plan lists but the diff misses is `SPEC_COMPLIANCE` `MISSING`.
- **Verify:** apply `## Verify gate`.
